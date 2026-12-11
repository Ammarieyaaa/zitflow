"""M8 – Ports et chemins d'export (PLNE)

Responsable : Membre 8
Type        : PLNE
Entrées     : ventes.csv (M7), data/noeuds.csv, data/arcs_routiers.csv, data/ports.csv, data/fret.csv, data/parametres.json
Sorties     : routes_export.csv, metrics.json
              -> outputs/<scenario>/m8_ports/
Fiche       : partie E du PDF (docs/ZitFlow_Document_Detaille.pdf) et modules/m8_ports/README.md

Lancer seul : python -m modules.m8_ports.optimizer     (avec les mocks ou les vraies sorties, < 60 s)
Signature   : run(scenario="reference", params=None) -> dict
              (décision du groupe : remplace la signature de la partie B4 du PDF)

Règles : aucune valeur numérique en dur (tout vient de data/ ou de params) ;
         TOUJOURS écrire metrics.json, même si le modèle est infaisable.
"""
from __future__ import annotations

import time

import pandas as pd

from common.io import (distance_km, load_params, parametrer_gurobi, read_data, read_input,  # noqa: F401
                       statut_gurobi, vide, write_metrics, write_output)

MODULE = "M8"
SORTIES = ['routes_export.csv']

MARCHE_LOCAL = "TN"        # la Tunisie n'est pas exportée : elle est livrée par M9
EPS_VOLUME_T = 1e-9        # un volume plus petit que ça est considéré comme nul (pas de décision à prendre)


def _noeud_usine(noeuds: pd.DataFrame, params: dict) -> str:
    """Nœud de départ « o » : le nœud routier de la ville de l'usine (params["usine"], S04 = Sousse = N01)."""
    sites = read_data("sites_candidats.csv").set_index("id_site")
    ville = sites.at[params["usine"], "ville"]
    candidats = noeuds.loc[noeuds["nom"] == ville, "id_noeud"]
    if candidats.empty:
        raise ValueError(f"La ville de l'usine ({ville}) n'est pas dans noeuds.csv.")
    return candidats.iloc[0]


def resoudre(donnees: dict, params: dict) -> dict:
    """Construit et résout le modèle PLNE sur des données déjà chargées.

    Séparée de run() pour pouvoir écrire le test à la main (tests/test_m8.py) sur de petites données.

    donnees : {"ventes": DataFrame (colonnes de ventes.csv), "noeuds": DataFrame, "arcs": DataFrame (arcs_routiers.csv), "ports": DataFrame, "fret": DataFrame}
    Renvoie : {"statut": "optimal" | "faisable" | "infaisable", "objectif": float | None,
               "nb_variables": int, "nb_contraintes": int, "indicateurs": dict,
               "sorties": {nom_fichier: DataFrame aux colonnes du contrat}}
    """
    import gurobipy as gp
    from gurobipy import GRB

    noeuds, arcs, ports, fret = donnees["noeuds"], donnees["arcs"], donnees["ports"], donnees["fret"]
    c = params["cout_tkm_huile"]                       # c : coût de transport routier (DT par t et par km)
    nom_noeud = noeuds.set_index("id_noeud")["nom"].to_dict()
    origine = _noeud_usine(noeuds, params)             # o : nœud de l'usine (Sousse)

    # ---- Ensembles et paramètres -------------------------------------------------------------
    # V_kt : volume exporté (t) vers le marché k la semaine t, TN exclue (traitée par M9).
    ventes = donnees["ventes"]
    ventes = ventes[ventes["id_marche"] != MARCHE_LOCAL]
    V = ventes.groupby(["id_marche", "semaine"])["volume_t"].sum()
    V = {kt: float(v) for kt, v in V.items() if v > EPS_VOLUME_T}      # (k, t) -> V_kt
    KT = sorted(V, key=lambda kt: (kt[1], kt[0]))                      # couples (marché, semaine) à décider

    # Arcs dans les DEUX sens : chaque ligne de arcs_routiers.csv donne deux arcs orientés (piège de la fiche).
    d = {}
    for r in arcs.itertuples():
        d[(r.de, r.vers)] = float(r.distance_km)
        d[(r.vers, r.de)] = float(r.distance_km)
    A = sorted(d)                                      # A : arcs orientés (i, j)
    N = list(noeuds["id_noeud"])                       # N : nœuds

    P = list(ports["id_port"])                         # Pt : ports
    noeud_port = ports.set_index("id_port")["id_noeud"].to_dict()      # nœud routier de chaque port
    phi = ports.set_index("id_port")["frais_dt_t"].astype(float).to_dict()           # φ_p : frais de port
    cap = ports.set_index("id_port")["capacite_t_sem"].astype(float).to_dict()       # Cap_p : capacité (t/semaine)
    psi = {(r.id_port, r.id_marche): float(r.fret_dt_t) for r in fret.itertuples()}  # ψ_pk : fret
    ports_k = {k: [p for p in P if (p, k) in psi] for k in {k for k, _ in KT}}       # ports qui desservent k
    T = sorted({t for _, t in KT})

    # ---- Modèle ------------------------------------------------------------------------------
    m = gp.Model("M8")
    parametrer_gurobi(m, params)
    # M8 est petit (résolu en moins d'une seconde) : on exige l'optimum exact. Avec l'écart de 2 % du projet,
    # Gurobi peut s'arrêter sur un détour inutile (ex. : un marché envoyé à Sfax par 514 km alors que Radès est libre).
    m.Params.MIPGap = 0.0

    # x_ijkt ∈ {0,1} : l'arc (i,j) est emprunté par le camion du marché k la semaine t (dessine le chemin).
    x = {(i, j, k, t): m.addVar(vtype=GRB.BINARY, name=f"x[{i},{j},{k},{t}]")
         for (k, t) in KT for (i, j) in A}
    # y_kpt ∈ {0,1} : le port p est choisi pour le marché k la semaine t.
    y = {(k, p, t): m.addVar(vtype=GRB.BINARY, name=f"y[{k},{p},{t}]")
         for (k, t) in KT for p in ports_k[k]}

    # Objectif : Min  Σ c·d_ij·V_kt·x_ijkt  (route)  +  Σ (φ_p + ψ_pk)·V_kt·y_kpt  (port + fret)
    cout_route = gp.quicksum(c * d[i, j] * V[k, t] * x[i, j, k, t] for (k, t) in KT for (i, j) in A)
    cout_port = gp.quicksum((phi[p] + psi[p, k]) * V[k, t] * y[k, p, t] for (k, t) in KT for p in ports_k[k])
    m.setObjective(cout_route + cout_port, GRB.MINIMIZE)

    # (1) Un seul port par marché et par semaine : le volume d'un marché n'est jamais coupé entre deux ports.
    for (k, t) in KT:
        m.addConstr(gp.quicksum(y[k, p, t] for p in ports_k[k]) == 1, name=f"un_port[{k},{t}]")

    # (2) Conservation du flux : un « camion » part de l'usine et arrive au port choisi.
    #     sortants − entrants = 1 à l'origine ; −y_kpt au nœud du port p ; 0 ailleurs (ville de passage).
    #     Si le port choisi est celui de l'usine (Sousse), 1 − 1 = 0 : aucun arc, distance nulle.
    sortants = {n: [] for n in N}
    entrants = {n: [] for n in N}
    for (i, j) in A:
        sortants[i].append((i, j))
        entrants[j].append((i, j))
    for (k, t) in KT:
        for n in N:
            sort = gp.quicksum(x[i, j, k, t] for (i, j) in sortants[n])
            entre = gp.quicksum(x[i, j, k, t] for (i, j) in entrants[n])
            cree = 1 if n == origine else 0
            absorbe = gp.quicksum(y[k, p, t] for p in ports_k[k] if noeud_port[p] == n)
            m.addConstr(sort - entre == cree - absorbe, name=f"flux[{n},{k},{t}]")

    # (3) Capacité des ports : Σ_k V_kt·y_kpt ≤ Cap_p (sans elle, tout irait au port le moins cher).
    for t in T:
        for p in P:
            marches_t = [k for (k, tt) in KT if tt == t and (k, p, t) in y]
            if marches_t:
                m.addConstr(gp.quicksum(V[k, t] * y[k, p, t] for k in marches_t) <= cap[p], name=f"cap[{p},{t}]")

    m.update()
    nb_variables, nb_contraintes = m.NumVars, m.NumConstrs

    # ---- Résolution --------------------------------------------------------------------------
    m.optimize()
    statut = statut_gurobi(m)
    if statut == "infaisable":
        # Pas de variable d'écart dans M8 : si les volumes dépassent les capacités des ports, le modèle est infaisable.
        return {"statut": statut, "objectif": None, "nb_variables": nb_variables,
                "nb_contraintes": nb_contraintes, "indicateurs": {},
                "sorties": {"routes_export.csv": vide("routes_export.csv")}}

    # ---- Lecture de la solution : port choisi + chemin reconstruit en suivant les arcs utilisés ----
    lignes = []
    charge = {(p, t): 0.0 for p in P for t in T}
    for (k, t) in KT:
        p = max(ports_k[k], key=lambda q: y[k, q, t].X)                # le port dont y_kpt vaut 1
        suivant = {i: j for (i, j) in A if x[i, j, k, t].X > 0.5}      # arc utilisé qui part de i
        chemin, dist, n = [origine], 0.0, origine
        while n != noeud_port[p] and n in suivant and len(chemin) <= len(N):
            dist += d[n, suivant[n]]
            n = suivant[n]
            chemin.append(n)
        cout = V[k, t] * (c * dist + phi[p] + psi[p, k])               # coût total de ce marché cette semaine
        charge[p, t] += V[k, t]
        lignes.append({"id_marche": k, "semaine": t, "id_port": p,
                       "chemin": ">".join(nom_noeud[n] for n in chemin),
                       "distance_km": round(dist, 1), "cout_dt": round(cout, 2)})
    routes = pd.DataFrame(lignes, columns=["id_marche", "semaine", "id_port", "chemin", "distance_km", "cout_dt"])

    volume_total = sum(V.values())
    indicateurs = {
        "ports_utilises": sorted(routes["id_port"].unique().tolist()),
        "volume_export_t": round(volume_total, 3),
        "cout_moyen_dt_t": round(m.ObjVal / volume_total, 2) if volume_total else 0.0,
        "charge_max_pct_par_port": {p: round(100 * max(charge[p, t] for t in T) / cap[p], 1) for p in P},
        # Paramètres utilisés pour ce calcul : la page de l'application les relit pour afficher des résultats cohérents.
        "cout_tkm_huile": c,
        "capacite_ports_t_sem": cap,
    }
    return {"statut": statut, "objectif": m.ObjVal, "nb_variables": nb_variables,
            "nb_contraintes": nb_contraintes, "indicateurs": indicateurs,
            "sorties": {"routes_export.csv": routes}}


def run(scenario: str = "reference", params: dict | None = None) -> dict:
    """Lit les entrées, résout, écrit les sorties et metrics.json. Renvoie le contenu de metrics.json."""
    params = params or load_params()
    debut = time.perf_counter()

    # Entrées : ventes de M7 (outputs/<scenario>/ sinon mock), données fixes de data/.
    # Les ventes vers la Tunisie sont retirées dans resoudre() : elles sont livrées par M9.
    ports = read_data("ports.csv")
    # Capacités modifiables depuis la page de l'application : params["capacites_ports_t_sem"] = {id_port: t/semaine}.
    capacites = params.get("capacites_ports_t_sem")
    if capacites:
        ports["capacite_t_sem"] = ports["id_port"].map(capacites).fillna(ports["capacite_t_sem"])
    donnees = {
        "ventes": read_input("ventes.csv", scenario),
        "noeuds": read_data("noeuds.csv"),
        "arcs": read_data("arcs_routiers.csv"),
        "ports": ports,
        "fret": read_data("fret.csv"),
    }

    res = resoudre(donnees, params)

    for fichier in SORTIES:
        write_output(res["sorties"].get(fichier, vide(fichier)), fichier, scenario=scenario)
    return write_metrics(MODULE, res["statut"], res["objectif"], time.perf_counter() - debut,
                         res["nb_variables"], res["nb_contraintes"], res["indicateurs"],
                         hypotheses=[
                             "Marchés export uniquement : la Tunisie (TN) est livrée par M9",
                             "Un seul port par marché et par semaine : le volume d'un marché n'est pas fractionné",
                             "Départ unique : l'usine (params « usine », nœud routier de sa ville)",
                             "Routes à double sens (chaque ligne de arcs_routiers.csv donne deux arcs)",
                             "Pas de variable d'écart : si les volumes dépassent les capacités des ports, statut infaisable",
                         ],
                         scenario=scenario)


if __name__ == "__main__":
    print(run())