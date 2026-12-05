"""M2 – Collecte des olives (PL)

Responsable : Membre 2
Entrées     : data/recolte.csv, huileries_ouvertes.csv (M1), data/parametres.json
Sorties     : collecte.csv, olives_perdues.csv, metrics.json
Signature   : run(scenario="reference", params=None) -> dict
"""
from __future__ import annotations

import time

import gurobipy as gp                      # bibliothèque d'optimisation
import pandas as pd                        # tableaux (DataFrame)
from gurobipy import GRB                   # constantes Gurobi (MINIMIZE, OPTIMAL...)

from common.io import (distance_km, load_params, parametrer_gurobi, read_data, read_input,
                       statut_gurobi, vide, write_metrics, write_output)

MODULE = "M2"                              # nom du module, écrit dans metrics.json
SORTIES = ["collecte.csv", "olives_perdues.csv"]   # fichiers que M2 doit produire


def resoudre(donnees: dict, params: dict) -> dict:
    """Le modèle mathématique. Ne lit ni n'écrit aucun fichier : c'est ce que le test appelle."""

    # ---- 1. Paramètres (tous viennent de parametres.json, rien en dur) ----
    c = params["cout_tkm_olives"]              # c = 0,12 DT par tonne et par km
    pi = params["penalite_olive_perdue_dt_t"]  # π = 2000 DT par tonne perdue
    dmax = params["distance_max_km"]           # Dmax = 250 km
    jours = params["jours_semaine"]            # 7 jours par semaine

    # ---- 2. Préparer les données ----
    hui = donnees["huileries"].set_index("id_site")        # tableau indexé par S01, S02...
    cap_sem = {s: jours * float(hui.capacite_t_jour[s])    # capacité par SEMAINE = 7 x t/jour
               for s in hui.index}
    d = donnees["distances"]                               # d[(zone, site)] en km
    r = {(x.id_zone, int(x.semaine)): float(x.olives_t)    # r[(zone, semaine)] = olives récoltées
         for x in donnees["recolte"].itertuples()}
    Z = sorted({z for z, _ in r})              # liste des zones
    T = sorted({t for _, t in r})              # liste des semaines
    S = sorted(cap_sem)                        # liste des huileries OUVERTES (celles de M1)

    # ---- 3. Créer le modèle ----
    m = gp.Model("M2")                         # modèle vide
    parametrer_gurobi(m, params)               # TimeLimit, MIPGap, pas d'affichage

    # ---- 4. Variables (toutes continues et ≥ 0 : c'est un PL) ----
    f = m.addVars(Z, S, T, lb=0, name="f")     # f[z,s,t] : tonnes envoyées de z vers s la semaine t
    u = m.addVars(Z, T, lb=0, name="u")        # u[z,t]   : tonnes d'olives perdues

    # ---- 5. Objectif : transport + pénalité des olives perdues, à minimiser ----
    m.setObjective(
        gp.quicksum(c * d[z, s] * f[z, s, t] for z in Z for s in S for t in T)   # coût de transport
        + gp.quicksum(pi * u[z, t] for z in Z for t in T),                       # coût des pertes
        GRB.MINIMIZE)

    # ---- 6. Contraintes ----
    # (1) Pour chaque zone et semaine : ce qui part + ce qui est perdu = ce qui est récolté
    for z in Z:
        for t in T:
            m.addConstr(gp.quicksum(f[z, s, t] for s in S) + u[z, t] == r.get((z, t), 0.0))

    # (2) Pour chaque huilerie et semaine : total reçu <= 7 x capacité par jour
    for s in S:
        for t in T:
            m.addConstr(gp.quicksum(f[z, s, t] for z in Z) <= cap_sem[s])

    # (3) Si la zone est à plus de Dmax de l'huilerie : flux interdit (borne supérieure = 0)
    for z in Z:
        for s in S:
            if d[z, s] > dmax:
                for t in T:
                    f[z, s, t].UB = 0

    # ---- 7. Résoudre ----
    m.update()                                 # prend en compte tout ce qui précède
    nb_var, nb_con = m.NumVars, m.NumConstrs   # tailles du modèle (pour metrics.json)
    m.optimize()                               # Gurobi calcule la solution
    statut = statut_gurobi(m)                  # "optimal", "faisable" ou "infaisable"

    # ---- 8. Cas sans solution : sorties vides mais avec les bonnes colonnes ----
    if m.SolCount == 0:
        return {"statut": statut, "objectif": None, "nb_variables": nb_var,
                "nb_contraintes": nb_con, "indicateurs": {},
                "sorties": {"collecte.csv": vide("collecte.csv"),
                            "olives_perdues.csv": vide("olives_perdues.csv")}}

    # ---- 9. Construire les tableaux de sortie à partir de la solution (.X = valeur trouvée) ----
    collecte = pd.DataFrame(
        [(z, s, t, round(f[z, s, t].X, 4)) for z in Z for s in S for t in T if f[z, s, t].X > 1e-6],
        columns=["id_zone", "id_site", "semaine", "olives_t"])           # on garde les flux non nuls
    perdues = pd.DataFrame(
        [(z, t, round(u[z, t].X, 4)) for z in Z for t in T],
        columns=["id_zone", "semaine", "olives_perdues_t"])

    # ---- 10. Indicateurs pour metrics.json ----
    transport = sum(c * d[z, s] * f[z, s, t].X for z in Z for s in S for t in T)
    total_perdu = float(perdues.olives_perdues_t.sum())
    indicateurs = {"olives_perdues_t": round(total_perdu, 1),
                   "olives_perdues_pct": round(100 * total_perdu / sum(r.values()), 2),
                   "cout_transport_dt": round(transport, 0),
                   "cout_penalites_dt": round(pi * total_perdu, 0)}

    return {"statut": statut, "objectif": m.ObjVal, "nb_variables": nb_var,
            "nb_contraintes": nb_con, "indicateurs": indicateurs,
            "sorties": {"collecte.csv": collecte, "olives_perdues.csv": perdues}}


def run(scenario: str = "reference", params: dict | None = None) -> dict:
    """Lit les entrées, appelle resoudre(), écrit les sorties et metrics.json."""
    params = params or load_params()           # paramètres (ou ceux d'un scénario)
    debut = time.perf_counter()                # chrono

    # ---- Lire les entrées ----
    zones = read_data("zones.csv").set_index("id_zone")          # coordonnées des zones
    recolte = read_data("recolte.csv")                           # olives par zone et semaine
    huileries = read_input("huileries_ouvertes.csv", scenario)   # sortie de M1 (ou mock)
    h = huileries.set_index("id_site")

    # Distance routière de chaque zone à chaque huilerie ouverte (haversine x 1,3)
    distances = {(z, s): distance_km(zones.lat[z], zones.lon[z], h.lat[s], h.lon[s],
                                     params["facteur_detour"])
                 for z in zones.index for s in h.index}
    donnees = {"recolte": recolte, "huileries": huileries, "distances": distances}

    # ---- Résoudre ----
    res = resoudre(donnees, params)

    # ---- Écrire les sorties puis metrics.json (toujours) ----
    for fichier in SORTIES:
        write_output(res["sorties"].get(fichier, vide(fichier)), fichier, scenario=scenario)
    return write_metrics(MODULE, res["statut"], res["objectif"], time.perf_counter() - debut,
                         res["nb_variables"], res["nb_contraintes"], res["indicateurs"],
                         hypotheses=[f"capacité hebdomadaire = {params['jours_semaine']} x t/jour",
                                     f"distance max {params['distance_max_km']} km"],
                         scenario=scenario)


if __name__ == "__main__":
    print(run())