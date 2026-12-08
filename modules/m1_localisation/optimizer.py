"""M1 – Localisation des huileries (PLNE)

Responsable : Membre 1
Type        : PLNE
Entrées     : data/zones.csv (apport_t, lat, lon), data/sites_candidats.csv, data/parametres.json
Sorties     : huileries_ouvertes.csv, affectation_zones.csv, metrics.json
              -> outputs/<scenario>/m1_localisation/
Fiche       : partie E du PDF (docs/ZitFlow_Document_Detaille.pdf) et modules/m1_localisation/README.md

Lancer seul : python -m modules.m1_localisation.optimizer     (avec les mocks ou les vraies sorties, < 60 s)
Signature   : run(scenario="reference", params=None) -> dict
              (décision du groupe : remplace la signature de la partie B4 du PDF)

Règles : aucune valeur numérique en dur (tout vient de data/ ou de params) ;
         TOUJOURS écrire metrics.json, même si le modèle est infaisable.
"""
from __future__ import annotations

import time

import gurobipy as gp
from gurobipy import GRB
import pandas as pd

from common.io import (distance_km, load_params, parametrer_gurobi, read_data,
                       statut_gurobi, vide, write_metrics, write_output)

MODULE = "M1"
SORTIES = ["huileries_ouvertes.csv", "affectation_zones.csv"]


def resoudre(donnees: dict, params: dict) -> dict:
    """Construit et résout le modèle PLNE sur des données déjà chargées.

    Séparée de run() pour pouvoir écrire le test à la main (tests/test_m1.py) sur de petites données.

    donnees : {"zones": DataFrame (colonnes de zones.csv), "sites": DataFrame (colonnes de sites_candidats.csv), "distances": {(id_zone, id_site): km}}
    Renvoie : {"statut": "optimal" | "faisable" | "infaisable", "objectif": float | None,
               "nb_variables": int, "nb_contraintes": int, "indicateurs": dict,
               "sorties": {nom_fichier: DataFrame aux colonnes du contrat}}
    """
    zones_df: pd.DataFrame = donnees["zones"]
    sites_df: pd.DataFrame = donnees["sites"]
    distances: dict[tuple[str, str], float] = donnees["distances"]

    # Paramètres issus de parametres.json (aucune valeur numérique en dur)
    horizon_jours = float(params["jours_saison"])
    cout_tkm = float(params["cout_tkm_olives"])
    budget_max = float(params["budget_ouverture_dt"])
    distance_max = float(params["distance_max_km"])

    zones = list(zones_df["id_zone"])
    sites = list(sites_df["id_site"])

    apport = dict(zip(zones_df["id_zone"], zones_df["apport_t"]))
    cout_fixe = dict(zip(sites_df["id_site"], sites_df["cout_fixe_dt"]))
    capacite_jour = dict(zip(sites_df["id_site"], sites_df["capacite_t_jour"]))

    # Création du modèle Gurobi
    m = gp.Model("M1_Localisation")
    parametrer_gurobi(m, params)

    # Variables binaires :
    # y_s ∈ {0,1} = 1 si le site s est ouvert
    y = m.addVars(sites, vtype=GRB.BINARY, name="y")
    # a_zs ∈ {0,1} = 1 si la zone z est rattachée au site s
    a = m.addVars(zones, sites, vtype=GRB.BINARY, name="a")

    # Fonction objectif : Min Σ_s f_s·y_s + Σ_z Σ_s c·q_z·d_zs·a_zs
    obj_fixe = gp.quicksum(cout_fixe[s] * y[s] for s in sites)
    obj_transport = gp.quicksum(
        cout_tkm * apport[z] * distances[(z, s)] * a[z, s]
        for z in zones
        for s in sites
    )
    m.setObjective(obj_fixe + obj_transport, GRB.MINIMIZE)

    # Contrainte (1) : Σ_s a_zs = 1 pour chaque zone z (chaque zone a exactement une huilerie)
    for z in zones:
        m.addConstr(gp.quicksum(a[z, s] for s in sites) == 1, name=f"affectation_unique_{z}")

    # Contrainte (2) : a_zs <= y_s (on ne rattache une zone qu'à une huilerie ouverte)
    for z in zones:
        for s in sites:
            m.addConstr(a[z, s] <= y[s], name=f"ouverture_requise_{z}_{s}")

    # Contrainte (3) : Σ_z q_z·a_zs <= H·Cap_s·y_s (capacité sur les H=42 jours)
    for s in sites:
        m.addConstr(
            gp.quicksum(apport[z] * a[z, s] for z in zones) <= horizon_jours * capacite_jour[s] * y[s],
            name=f"capacite_saison_{s}",
        )

    # Contrainte (4) : Σ_s f_s·y_s <= B (budget d'ouverture)
    m.addConstr(
        gp.quicksum(cout_fixe[s] * y[s] for s in sites) <= budget_max,
        name="budget_ouverture",
    )

    # Contrainte (5) : a_zs = 0 si d_zs > D_max (zones trop éloignées)
    for z in zones:
        for s in sites:
            if distances[(z, s)] > distance_max:
                m.addConstr(a[z, s] == 0, name=f"distance_max_{z}_{s}")

    # Résolution
    m.optimize()
    statut = statut_gurobi(m)
    nb_variables = m.NumVars
    nb_contraintes = m.NumConstrs

    if statut == "infaisable" or m.SolCount == 0:
        return {
            "statut": "infaisable",
            "objectif": None,
            "nb_variables": nb_variables,
            "nb_contraintes": nb_contraintes,
            "indicateurs": {
                "nb_huileries_ouvertes": 0,
                "cout_fixe_dt": 0.0,
                "cout_transport_dt": 0.0,
            },
            "sorties": {
                "huileries_ouvertes.csv": vide("huileries_ouvertes.csv"),
                "affectation_zones.csv": vide("affectation_zones.csv"),
            },
        }

    # Extraction des sites ouverts
    sites_ouverts = [s for s in sites if y[s].X > 0.5]
    huileries_df = sites_df[sites_df["id_site"].isin(sites_ouverts)].copy().reset_index(drop=True)

    # Extraction des affectations zone -> site
    lignes_affectation = []
    for z in zones:
        for s in sites:
            if a[z, s].X > 0.5:
                lignes_affectation.append(
                    {
                        "id_zone": z,
                        "id_site": s,
                        "distance_km": round(float(distances[(z, s)]), 4),
                    }
                )
    affectation_df = pd.DataFrame(
        lignes_affectation,
        columns=["id_zone", "id_site", "distance_km"],
    )

    cout_fixe_total = float(sum(cout_fixe[s] for s in sites_ouverts))
    cout_transport_total = float(
        sum(
            cout_tkm * apport[row["id_zone"]] * distances[(row["id_zone"], row["id_site"])]
            for row in lignes_affectation
        )
    )
    objectif = float(m.ObjVal)

    return {
        "statut": statut,
        "objectif": round(objectif, 2),
        "nb_variables": nb_variables,
        "nb_contraintes": nb_contraintes,
        "indicateurs": {
            "nb_huileries_ouvertes": len(sites_ouverts),
            "cout_fixe_dt": round(cout_fixe_total, 2),
            "cout_transport_dt": round(cout_transport_total, 2),
        },
        "sorties": {
            "huileries_ouvertes.csv": huileries_df,
            "affectation_zones.csv": affectation_df,
        },
    }


def run(scenario: str = "reference", params: dict | None = None) -> dict:
    """Lit les entrées, résout, écrit les sorties et metrics.json. Renvoie le contenu de metrics.json."""
    params = params or load_params()
    debut = time.perf_counter()

    # 1. Lecture des entrées
    zones = read_data("zones.csv")
    sites = read_data("sites_candidats.csv")
    distances: dict[tuple[str, str], float] = {}
    for _, row_z in zones.iterrows():
        for _, row_s in sites.iterrows():
            distances[(row_z["id_zone"], row_s["id_site"])] = distance_km(
                float(row_z["lat"]),
                float(row_z["lon"]),
                float(row_s["lat"]),
                float(row_s["lon"]),
                facteur_detour=params.get("facteur_detour"),
            )

    donnees = {
        "zones": zones,
        "sites": sites,
        "distances": distances,
    }

    # 2. Modélisation et résolution
    res = resoudre(donnees, params)

    # 3. Écriture des sorties, puis metrics.json (TOUJOURS, même si infaisable)
    for fichier in SORTIES:
        write_output(res["sorties"].get(fichier, vide(fichier)), fichier, scenario=scenario)

    hypotheses = [
        f"capacite sur {int(params['jours_saison'])} jours",
        f"distance max {params['distance_max_km']} km",
        f"budget ouverture {params['budget_ouverture_dt']} DT",
    ]
    return write_metrics(
        MODULE,
        res["statut"],
        res["objectif"],
        time.perf_counter() - debut,
        res["nb_variables"],
        res["nb_contraintes"],
        res["indicateurs"],
        hypotheses=hypotheses,
        scenario=scenario,
    )


if __name__ == "__main__":
    print(run())