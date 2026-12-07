"""M9 – Tournées de livraison (PLNE)

Responsable : Membre 9
Type        : PLNE
Entrées     : ventes.csv (marché TN, M7), data/clients.csv, data/parametres.json
Sorties     : tournees.csv, metrics.json
              -> outputs/<scenario>/m9_tournees/
Fiche       : partie E du PDF (docs/ZitFlow_Document_Detaille.pdf) et modules/m9_tournees/README.md

Lancer seul : python -m modules.m9_tournees.optimizer     (avec les mocks ou les vraies sorties, < 60 s)
Signature   : run(scenario="reference", params=None) -> dict
              (décision du groupe : remplace la signature de la partie B4 du PDF)

Règles : aucune valeur numérique en dur (tout vient de data/ ou de params) ;
         TOUJOURS écrire metrics.json, même si le modèle est infaisable.
"""
from __future__ import annotations

import time

import gurobipy as gp
import pandas as pd
from gurobipy import GRB

from common.contract import CONTRACT
from common.io import (distance_km, load_params, parametrer_gurobi, read_data, read_input,
                       statut_gurobi, vide, write_metrics, write_output)

MODULE = "M9"
SORTIES = ["tournees.csv"]
MARCHE_LIVRE = "TN"  # M9 ne livre que les clients tunisiens


def _dist(distances: dict, i: str, j: str) -> float:
    """Distance i -> j en km ; la table peut ne contenir qu'un seul sens."""
    if (i, j) in distances:
        return float(distances[(i, j)])
    return float(distances[(j, i)])


def resoudre(donnees: dict, params: dict) -> dict:
    """Construit et résout le modèle PLNE d'UNE semaine sur des données déjà chargées.

    Séparée de run() pour pouvoir écrire le test à la main (tests/test_m9.py) sur de petites données.

    donnees : {"clients": DataFrame (colonnes de clients.csv), "demande_t": ventes TN de la semaine (t),
               "distances": {(i, j): km} avec i, j ∈ {usine} ∪ clients, "semaine": int}
    Renvoie : {"statut": "optimal" | "faisable" | "infaisable", "objectif": float | None,
               "nb_variables": int, "nb_contraintes": int, "indicateurs": dict,
               "sorties": {nom_fichier: DataFrame aux colonnes du contrat}}
    """
    # --- Paramètres (tous lus dans params) ---------------------------------
    depot = params["usine"]                    # usine de Sousse (S04)
    K = list(range(1, params["camions"] + 1))  # camions 1..3
    Q = params["cap_camion_t"]                 # capacité d'un camion (t)
    s = params["service_min"]                  # temps de service chez un client (min)
    L = params["journee_min"]                  # durée max de la journée (min depuis 6h)
    c = params["cout_km_camion"]               # coût par km (DT)
    vitesse = params["vitesse_kmh"]
    semaine = donnees["semaine"]

    # --- Demande de chaque client : ventes TN de la semaine × part du client
    cl = donnees["clients"].set_index("id_client")
    parts = cl["part_demande"].astype(float)
    q = float(donnees["demande_t"]) * parts / parts.sum()  # normalisé : marche que la part soit en % ou en fraction
    q = q[q > 0]                                           # on ne livre que les clients qui commandent
    C = list(q.index)

    if not C:  # rien à livrer cette semaine
        return {"statut": "optimal", "objectif": 0.0, "nb_variables": 0, "nb_contraintes": 0,
                "indicateurs": {"km": 0.0, "nb_camions": 0},
                "sorties": {"tournees.csv": vide("tournees.csv")}}

    e = cl["debut_min"].astype(float).to_dict()  # ouverture de la fenêtre (min depuis 6h)
    l = cl["fin_min"].astype(float).to_dict()    # fermeture de la fenêtre

    # --- Distances (km) et temps de trajet (min) ----------------------------
    V = [depot] + C
    arcs = [(i, j) for i in V for j in V if i != j]
    d = {(i, j): _dist(donnees["distances"], i, j) for (i, j) in arcs}
    t = {(i, j): d[i, j] / vitesse * 60 for (i, j) in arcs}

    # Big-M propre à chaque arc : M_ij >= T_i + s + t_ij quand T_j peut valoir 0, donc l_i + s + t_ij.
    # Plus petit que le M global = relaxation plus serrée = résolution beaucoup plus rapide.
    def M_arc(i, j):
        return (0 if i == depot else l[i] + s) + t[i, j]

    # Arcs impossibles, fixés à 0 : arriver trop tard chez j même en partant au plus tôt de i,
    # ou deux clients dont les commandes ne tiennent pas dans un seul camion.
    def arc_possible(i, j):
        if i == depot or j == depot:
            return True
        return e[i] + s + t[i, j] <= l[j] and q[i] + q[j] <= Q

    # --- Modèle ---------------------------------------------------------------
    m = gp.Model("M9")
    parametrer_gurobi(m, params)

    arcs_ok = [(i, j) for (i, j) in arcs if arc_possible(i, j)]
    arcs_set = set(arcs_ok)
    x = {(i, j, k): m.addVar(vtype=GRB.BINARY, name=f"x_{i}_{j}_{k}") for (i, j) in arcs_ok for k in K}
    y = {(a, k): m.addVar(vtype=GRB.BINARY, name=f"y_{a}_{k}") for a in C for k in K}
    T = {(a, k): m.addVar(lb=0.0, name=f"T_{a}_{k}") for a in C for k in K}  # début de service (min depuis 6h)

    # Objectif : kilomètres parcourus × coût par km
    m.setObjective(gp.quicksum(c * d[i, j] * x[i, j, k] for (i, j) in arcs_ok for k in K), GRB.MINIMIZE)

    # (1) Chaque client est servi par exactement un camion
    for a in C:
        m.addConstr(gp.quicksum(y[a, k] for k in K) == 1, name=f"c1_{a}")

    # (2) On entre et on sort d'un client servi par k (et seulement de celui-là)
    for a in C:
        for k in K:
            m.addConstr(gp.quicksum(x[i, a, k] for i in V if (i, a) in arcs_set) == y[a, k], name=f"c2in_{a}_{k}")
            m.addConstr(gp.quicksum(x[a, j, k] for j in V if (a, j) in arcs_set) == y[a, k], name=f"c2out_{a}_{k}")

    # (3) Chaque camion part au plus une fois du dépôt et y revient
    sortie_depot = {k: gp.quicksum(x[depot, j, k] for j in C if (depot, j) in arcs_set) for k in K}
    for k in K:
        m.addConstr(sortie_depot[k] <= 1, name=f"c3out_{k}")
        m.addConstr(gp.quicksum(x[i, depot, k] for i in C if (i, depot) in arcs_set) == sortie_depot[k], name=f"c3in_{k}")
    # Casse la symétrie (camions identiques) : le camion k+1 ne sort que si le camion k sort
    for k in K[:-1]:
        m.addConstr(sortie_depot[k] >= sortie_depot[k + 1], name=f"sym_{k}")

    # Coupe valide : il faut au moins ceil(demande totale / Q) camions (borne l'optimum plus serré, résolution plus rapide)
    m.addConstr(gp.quicksum(sortie_depot[k] for k in K) >= -(-float(q.sum()) // Q), name="nb_camions_min")

    # (4) Capacité du camion
    for k in K:
        m.addConstr(gp.quicksum(q[a] * y[a, k] for a in C) <= Q, name=f"c4_{k}")

    # (5) Temps : arrivée chez j >= arrivée chez i + service + trajet. Cette contrainte élimine aussi les sous-tours
    #     (service > 0 : un cycle entre clients voudrait T_i >= T_i + qqch).
    #     Le dépôt n'est PAS dans la contrainte entrante : départ à la minute 0, puis retour traité à part en (6).
    for k in K:
        for a in C:
            m.addConstr(T[a, k] >= t[depot, a] - M_arc(depot, a) * (1 - x[depot, a, k]), name=f"c5dep_{a}_{k}")
            for b in C:
                if (a, b) in arcs_set:
                    m.addConstr(T[b, k] >= T[a, k] + s + t[a, b] - M_arc(a, b) * (1 - x[a, b, k]),
                                name=f"c5_{a}_{b}_{k}")

    # (6) Fenêtres de temps (si le client est servi par k) et retour au dépôt avant la fin de la journée
    for k in K:
        for a in C:
            m.addConstr(T[a, k] >= e[a] * y[a, k], name=f"c6lo_{a}_{k}")
            m.addConstr(T[a, k] <= l[a] * y[a, k], name=f"c6hi_{a}_{k}")
            m.addConstr(T[a, k] + s + t[a, depot] <= L + M_arc(a, depot) * (1 - x[a, depot, k]), name=f"c6ret_{a}_{k}")

    m.optimize()
    statut = statut_gurobi(m)
    m.update()
    nb_var, nb_con = m.NumVars, m.NumConstrs

    if statut == "infaisable":
        return {"statut": statut, "objectif": None, "nb_variables": nb_var, "nb_contraintes": nb_con,
                "indicateurs": {"km": 0.0, "nb_camions": 0},
                "sorties": {"tournees.csv": vide("tournees.csv")}}

    # --- Lecture de la solution : on suit le chemin de chaque camion --------------
    lignes, km_total, id_camion = [], 0.0, 0
    for k in K:
        suivant = {i: j for (i, j) in arcs_ok if x[i, j, k].X > 0.5}
        if depot not in suivant:
            continue  # camion non utilisé
        id_camion += 1
        i, depart, ordre = depot, 0.0, 0
        while True:
            j = suivant[i]
            ordre += 1
            arrivee = depart + t[i, j]
            if j == depot:
                charge = 0.0
            else:
                arrivee = max(arrivee, e[j])  # le camion attend si le client n'a pas encore ouvert
                charge = float(q[j])
            lignes.append({"semaine": semaine, "id_camion": id_camion, "ordre": ordre, "de": i, "vers": j,
                           "distance_km": round(d[i, j], 3), "arrivee_min": round(arrivee, 2),
                           "charge_t": round(charge, 3)})
            km_total += d[i, j]
            if j == depot:
                break
            depart = arrivee + s
            i = j

    tournees = pd.DataFrame(lignes, columns=CONTRACT["tournees.csv"])
    return {"statut": statut, "objectif": float(m.ObjVal), "nb_variables": nb_var, "nb_contraintes": nb_con,
            "indicateurs": {"km": round(km_total, 2), "nb_camions": id_camion},
            "sorties": {"tournees.csv": tournees}}


def run(scenario: str = "reference", params: dict | None = None) -> dict:
    """Lit les entrées, résout, écrit les sorties et metrics.json. Renvoie le contenu de metrics.json."""
    params = params or load_params()
    debut = time.perf_counter()

    # --- Entrées ----------------------------------------------------------------
    ventes = read_input("ventes.csv", scenario)
    demande = ventes[ventes["id_marche"] == MARCHE_LIVRE].groupby("semaine")["volume_t"].sum()
    semaines = sorted(int(w) for w in ventes["semaine"].unique())

    clients = read_data("clients.csv")
    sites = read_data("sites_candidats.csv").set_index("id_site")
    depot = params["usine"]
    coord = {r.id_client: (r.lat, r.lon) for r in clients.itertuples()}
    coord[depot] = (sites.loc[depot, "lat"], sites.loc[depot, "lon"])
    distances = {(i, j): distance_km(*coord[i], *coord[j], facteur_detour=params["facteur_detour"])
                 for i in coord for j in coord if i != j}

    # --- Une résolution par semaine ----------------------------------------------
    # Deux semaines avec la même demande TN donnent les mêmes tournées : on résout une seule fois.
    resultats, deja_resolu = [], {}
    for w in semaines:
        dem = round(float(demande.get(w, 0.0)), 6)
        if dem not in deja_resolu:
            deja_resolu[dem] = resoudre({"clients": clients, "demande_t": dem, "distances": distances,
                                         "semaine": w}, params)
        res = deja_resolu[dem]
        tourn = res["sorties"]["tournees.csv"].copy()
        tourn["semaine"] = w
        resultats.append({**res, "sorties": {"tournees.csv": tourn}})

    statuts = [r["statut"] for r in resultats]
    if "infaisable" in statuts:
        statut = "infaisable"
    elif "faisable" in statuts:
        statut = "faisable"
    else:
        statut = "optimal"

    # Paramètres de ce calcul, gardés dans metrics.json pour que la page M9 affiche des résultats cohérents
    # (capacité, coût au km) même après un rechargement du navigateur ou un lancement par l'orchestrateur.
    parametres_calcul = {"camions_max": params["camions"], "capacite_camion_t": params["cap_camion_t"],
                         "cout_km_dt": params["cout_km_camion"]}

    # --- Sorties ----------------------------------------------------------------
    if statut == "infaisable":
        tournees, objectif = vide("tournees.csv"), None
        indicateurs = {"km": 0.0, "nb_camions": 0, **parametres_calcul,
                       "semaines_infaisables": [w for w, r in zip(semaines, resultats) if r["statut"] == "infaisable"]}
    else:
        morceaux = [r["sorties"]["tournees.csv"] for r in resultats if not r["sorties"]["tournees.csv"].empty]
        tournees = pd.concat(morceaux, ignore_index=True) if morceaux else vide("tournees.csv")
        objectif = sum(r["objectif"] for r in resultats)
        indicateurs = {"km": round(sum(r["indicateurs"]["km"] for r in resultats), 2),
                       "nb_camions": max(r["indicateurs"]["nb_camions"] for r in resultats), **parametres_calcul}

    write_output(tournees, "tournees.csv", scenario=scenario)
    return write_metrics(
        MODULE, statut, objectif, time.perf_counter() - debut,
        max(r["nb_variables"] for r in resultats), max(r["nb_contraintes"] for r in resultats), indicateurs,
        hypotheses=[
            f"un modèle par semaine ; {params['camions']} camions de {params['cap_camion_t']} t partant de "
            f"l'usine {params['usine']} à la minute 0 (6h00)",
            "demande d'un client = ventes TN de la semaine × part_demande (normalisée)",
            "arrivee_min = début de service (le camion attend si le client n'a pas encore ouvert)",
            f"distances = haversine × {params['facteur_detour']} ; nb_variables et nb_contraintes = modèle le plus gros",
        ],
        scenario=scenario)


if __name__ == "__main__":
    print(run())