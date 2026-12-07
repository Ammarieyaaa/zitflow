"""M3 – Planification de la production (PLM).

Responsable : Membre 3
Type        : PLM
Entrées     : collecte.csv (M2), huileries_ouvertes.csv (M1), personnel.csv (M4, boucle 2),
              data/qualites.csv, data/produits.csv, data/parametres.json
Sorties     : production.csv, metrics.json
              -> outputs/<scenario>/m3_production/
Fiche       : partie E du PDF (docs/ZitFlow_Document_Detaille.pdf) et modules/m3_production/README.md

Lancer seul : python -m modules.m3_production.optimizer [--scenario reference]
Signature   : run(scenario="reference", params=None) -> dict
"""
from __future__ import annotations

import argparse
import time

import gurobipy as gp
import pandas as pd
from gurobipy import GRB

from common.contract import CONTRACT
from common.io import (dossier_module, load_params, parametrer_gurobi, read_data,
                       read_input, statut_gurobi, vide, write_metrics, write_output)

MODULE = "M3"
SORTIES = ["production.csv"]

# Correspondance qualité -> produit pour valoriser l'huile dans l'objectif
MAPPING_QUALITE_PRODUIT = {"Q1": "EV", "Q2": "V", "Q3": "VC"}


def _en_fraction(series: pd.Series) -> pd.Series:
    """Normalise des parts exprimées en fractions (0.55) ou en pourcentages (55)."""
    return series / 100.0 if series.sum() > 1.5 else series


def resoudre(donnees: dict, params: dict) -> dict:
    """Construit et résout le modèle PLM sur des données déjà chargées.

    donnees : {
        "collecte": DataFrame (colonnes de collecte.csv),
        "huileries": DataFrame (colonnes de huileries_ouvertes.csv),
        "qualites": DataFrame (colonnes de qualites.csv),
        "produits": DataFrame (colonnes de produits.csv),
        "lignes_max": {(id_site, semaine): int} ou None,
        "semaines": [1, ..., 6] (optionnel),
    }
    """
    rho = float(params["rendement"])                      # rendement olives -> huile (0,20)
    K = float(params["cout_lancement_ligne_dt"])          # coût fixe hebdo par ligne lancée (6 000 DT)
    c = float(params["cout_trituration_dt_t"])            # coût variable de trituration (45 DT/t)
    h = float(params["cout_stock_olives_dt_t"])           # coût de stockage d'olives (15 DT/t·sem)
    pi = float(params["penalite_olive_perdue_dt_t"])      # pénalité si olives non traitées (2 000 DT/t)
    jours = float(params["jours_semaine"])                # 7 jours/semaine
    mapping = params.get("mapping_qualite_produit", MAPPING_QUALITE_PRODUIT)

    huileries = donnees["huileries"]
    collecte = donnees["collecte"]
    qualites = donnees["qualites"]
    produits = donnees["produits"]
    lignes_max = donnees.get("lignes_max") or {}

    if huileries.empty:
        return {
            "statut": "infaisable", "objectif": None, "nb_variables": 0,
            "nb_contraintes": 0, "indicateurs": {},
            "sorties": {"production.csv": vide("production.csv")},
        }

    S_ids = sorted(huileries["id_site"].unique())
    nb_lignes = dict(zip(huileries["id_site"], huileries["nb_lignes"].astype(int)))
    cap_ligne = {
        s: float(cap) / nb_lignes[s] * jours
        for s, cap in zip(huileries["id_site"], huileries["capacite_t_jour"])
    }

    if donnees.get("semaines"):
        T = [int(t) for t in donnees["semaines"]]
    elif not collecte.empty:
        T = [int(t) for t in sorted(collecte["semaine"].unique())]
    else:
        T = list(range(1, len(params["profil_recolte"]) + 1))

    a0 = dict(zip(qualites["id_qualite"], _en_fraction(qualites["part_fraiches"].astype(float))))
    a1 = dict(zip(qualites["id_qualite"], _en_fraction(qualites["part_stockees"].astype(float))))
    Q = list(a0)
    prix_vrac = dict(zip(produits["id_produit"], produits["prix_vrac_dt_t"].astype(float)))
    valeur = {q: float(prix_vrac[mapping[q]]) for q in Q}

    R = (
        collecte.groupby(["id_site", "semaine"])["olives_t"].sum().to_dict()
        if not collecte.empty else {}
    )
    W = {
        (s, t): min(nb_lignes[s], max(0, int(lignes_max.get((s, t), nb_lignes[s]))))
        for s in S_ids for t in T
    }

    m = gp.Model("M3")
    parametrer_gurobi(m, params)

    # Variables de décision
    P0 = m.addVars(S_ids, T, lb=0.0, name="P0")                          # olives triturées fraîches (t)
    P1 = m.addVars(S_ids, T, lb=0.0, name="P1")                          # olives stockées triturées (t)
    St = m.addVars(S_ids, T, lb=0.0, name="S")                           # olives mises en stock en t (t)
    U = m.addVars(S_ids, T, lb=0.0, name="U")                            # variable d'écart : non traitées (t)
    w = m.addVars(S_ids, T, vtype=GRB.INTEGER, lb=0, ub=W, name="w")     # (5) w_st <= W_st, entier

    # Contraintes (1) à (4) de la fiche M3
    for s in S_ids:
        for idx, t in enumerate(T):
            # (1) Bilan des olives reçues : triturées fraîches + mises en stock (+ écart U) = reçues
            m.addConstr(P0[s, t] + St[s, t] + U[s, t] == float(R.get((s, t), 0.0)), f"c1_{s}_{t}")
            # (2) Les olives stockées sont triturées la semaine suivante (0 la première semaine)
            m.addConstr(P1[s, t] == (St[s, T[idx - 1]] if idx > 0 else 0.0), f"c2_{s}_{t}")
            # (4) Capacité hebdomadaire des lignes lancées
            m.addConstr(P0[s, t] + P1[s, t] <= cap_ligne[s] * w[s, t], f"c4_{s}_{t}")
        # (3) Stock final nul en fin d'horizon
        m.addConstr(St[s, T[-1]] == 0.0, f"c3_{s}")

    # Objectif : coût de production (+ pénalité U) moins valeur de l'huile produite
    cout = gp.quicksum(
        K * w[s, t] + c * (P0[s, t] + P1[s, t]) + h * St[s, t] + pi * U[s, t]
        for s in S_ids for t in T
    )
    valeur_huile = gp.quicksum(
        valeur[q] * rho * (a0[q] * P0[s, t] + a1[q] * P1[s, t])
        for s in S_ids for t in T for q in Q
    )
    m.setObjective(cout - valeur_huile, GRB.MINIMIZE)

    m.update()
    nb_var, nb_con = m.NumVars, m.NumConstrs
    m.optimize()
    statut = statut_gurobi(m)

    if m.SolCount == 0:
        return {
            "statut": statut, "objectif": None, "nb_variables": nb_var,
            "nb_contraintes": nb_con, "indicateurs": {},
            "sorties": {"production.csv": vide("production.csv")},
        }

    def _val(v) -> float:
        x = v.X
        return 0.0 if abs(x) < 1e-6 else round(x, 6)

    lignes = []
    for s in S_ids:
        for t in T:
            p0, p1 = _val(P0[s, t]), _val(P1[s, t])
            ligne = {
                "id_site": s,
                "semaine": t,
                "olives_fraiches_t": p0,
                "olives_stockees_t": _val(St[s, t]),  # convention : olives MISES en stock la semaine t
                "lignes_lancees": int(round(w[s, t].X)),
            }
            for q in Q:
                ligne[f"huile_{q}_t"] = round(rho * (a0[q] * p0 + a1[q] * p1), 6)
            lignes.append(ligne)

    df = pd.DataFrame(lignes, columns=CONTRACT["production.csv"])
    huile_tot = float(sum(df[f"huile_{q}_t"].sum() for q in Q))
    indicateurs = {
        "huile_totale_t": round(huile_tot, 2),
        **{f"huile_{q}_t": round(float(df[f"huile_{q}_t"].sum()), 2) for q in Q},
        "olives_stockees_total_t": round(float(df["olives_stockees_t"].sum()), 2),
        "olives_non_traitees_t": round(sum(_val(U[s, t]) for s in S_ids for t in T), 2),
        "lignes_lancees_total": int(df["lignes_lancees"].sum()),
        "nb_huileries": len(S_ids),
        "cout_production_dt": round(cout.getValue(), 2),
        "valeur_huile_dt": round(valeur_huile.getValue(), 2),
    }

    return {
        "statut": statut,
        "objectif": round(float(m.ObjVal), 2),
        "nb_variables": nb_var,
        "nb_contraintes": nb_con,
        "indicateurs": indicateurs,
        "sorties": {"production.csv": df},
    }


def run(scenario: str = "reference", params: dict | None = None) -> dict:
    """Lit les entrées, résout M3, écrit production.csv et metrics.json."""
    p = load_params()
    if params:
        p.update(params)
    debut = time.perf_counter()

    huileries = read_input("huileries_ouvertes.csv", scenario)
    collecte = read_input("collecte.csv", scenario)
    qualites = read_data("qualites.csv")
    produits = read_data("produits.csv")

    # Boucle 2 : lire personnel.csv uniquement s'il a déjà été produit par M4 dans ce scénario
    # (ne pas lire le mock de M4 au 1er passage avant M4).
    lignes_max = None
    if not p.get("ignorer_personnel", False):
        chemin_pers = dossier_module("M4", scenario) / "personnel.csv"
        if chemin_pers.exists():
            pers = pd.read_csv(chemin_pers, encoding="utf-8")
            lignes_max = {(r.id_site, int(r.semaine)): int(r.lignes_max) for r in pers.itertuples()}

    semaines = list(range(1, len(p["profil_recolte"]) + 1))
    donnees = {
        "collecte": collecte,
        "huileries": huileries,
        "qualites": qualites,
        "produits": produits,
        "lignes_max": lignes_max,
        "semaines": semaines,
    }

    res = resoudre(donnees, p)
    for fichier in SORTIES:
        write_output(res["sorties"].get(fichier, vide(fichier)), fichier, scenario=scenario)

    return write_metrics(
        MODULE,
        res["statut"],
        res["objectif"],
        time.perf_counter() - debut,
        res["nb_variables"],
        res["nb_contraintes"],
        res["indicateurs"],
        hypotheses=[
            "w entier (PLM), borne = min(nb_lignes, lignes_max de M4)",
            "olives stockées 1 semaine max, stock final nul",
            "olives_stockees_t = olives mises en stock la semaine t",
            "variable d'écart : olives non traitées pénalisées (penalite_olive_perdue_dt_t)",
            f"valorisation de l'huile par mapping qualité->produit {p.get('mapping_qualite_produit', MAPPING_QUALITE_PRODUIT)}",
            "objectif = coût - valeur de l'huile (négatif si rentable)",
        ],
        scenario=scenario,
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenario", default="reference")
    args = ap.parse_args()
    print(run(scenario=args.scenario))
