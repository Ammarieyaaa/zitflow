"""M7 – Allocation aux marchés (PL)

Responsable : Membre 7
Type        : PL
Entrées     : conditionnement.csv (M6), data/marches.csv, data/prix_marches.csv, data/produits.csv, data/parametres.json
Sorties     : ventes.csv, manques.csv, metrics.json -> outputs/<scenario>/m7_marches/
Lancer seul : python -m modules.m7_marches.optimizer
"""
from __future__ import annotations

import time

import gurobipy as gp
import pandas as pd
from gurobipy import GRB

from common.io import (load_params, parametrer_gurobi, read_data, read_input,
                       statut_gurobi, vide, write_metrics, write_output)

MODULE = "M7"
SORTIES = ["ventes.csv", "manques.csv"]
EPS = 1e-6  # en dessous, une quantité est du bruit numérique (0 en pratique)


def _ensemble(texte: str) -> set:
    """'BT;BD' -> {'BT', 'BD'} (format des colonnes formats et produits de marches.csv)."""
    return set(str(texte).split(";"))


def resoudre(donnees: dict, params: dict) -> dict:
    """Construit et résout le PL de M7 sur des données déjà chargées."""
    cond = donnees["conditionnement"]
    marches = donnees["marches"].set_index("id_marche")
    prix_cond = {(r.id_marche, r.id_format): float(r.prix_dt_t)
                 for r in donnees["prix_marches"].itertuples()}
    prix_vrac = donnees["produits"].set_index("id_produit")["prix_vrac_dt_t"].astype(float).to_dict()
    kappa = float(params["cout_stock_huile_dt_t"])          # coût de stock (DT/t/semaine)
    pi_manque = float(params["penalite_manque_contrat_dt_t"])  # pénalité de manque (DT/t)

    # --- Ensembles et paramètres --------------------------------------------------
    offre = {(r.id_produit, r.id_format, int(r.semaine)): float(r.volume_t)
             for r in cond.groupby(["id_produit", "id_format", "semaine"], as_index=False)["volume_t"].sum().itertuples()}
    semaines = sorted({t for _, _, t in offre})
    pf = sorted({(p, f) for p, f, _ in offre})               # couples produit/format réellement conditionnés
    marche_ids = list(marches.index)
    demande = marches["demande_t_sem"].astype(float).to_dict()
    contrat = marches["contrat_min_t_sem"].astype(float).to_dict()
    transport = marches["transport_dt_t"].astype(float).to_dict()

    # Contrainte (4) par construction : on ne garde que les combinaisons acceptées par le marché.
    prix = {}
    for m, r in marches.iterrows():
        formats, produits = _ensemble(r["formats"]), _ensemble(r["produits"])
        for p, f in pf:
            if f in formats and p in produits:
                prix[(p, f, m)] = prix_vrac[p] if f == "VR" else prix_cond[(m, f)]

    # --- Modèle -------------------------------------------------------------------
    mod = gp.Model("M7")
    parametrer_gurobi(mod, params)
    v = mod.addVars([(p, f, m, t) for (p, f, m) in prix for t in semaines], lb=0.0, name="v")
    st = mod.addVars([(p, f, t) for (p, f) in pf for t in semaines], lb=0.0, name="st")
    sl = mod.addVars([(m, t) for m in marche_ids for t in semaines], lb=0.0, name="sl")

    # (1) Bilan de stock : ventes + stock fin de semaine = conditionné + stock de la semaine précédente
    for p, f in pf:
        for i, t in enumerate(semaines):
            precedent = st[p, f, semaines[i - 1]] if i > 0 else 0.0
            ventes = gp.quicksum(v[p, f, m, t] for m in marche_ids if (p, f, m) in prix)
            mod.addConstr(ventes + st[p, f, t] == offre.get((p, f, t), 0.0) + precedent,
                          name=f"bilan_{p}_{f}_{t}")

    for m in marche_ids:
        for t in semaines:
            total = gp.quicksum(v[p, f, mm, t] for (p, f, mm) in prix if mm == m)
            mod.addConstr(total <= demande[m], name=f"demande_{m}_{t}")             # (2)
            mod.addConstr(total + sl[m, t] >= contrat[m], name=f"contrat_{m}_{t}")  # (3)

    mod.setObjective(
        gp.quicksum((prix[p, f, m] - transport[m]) * v[p, f, m, t] for (p, f, m) in prix for t in semaines)
        - kappa * st.sum() - pi_manque * sl.sum(),
        GRB.MAXIMIZE)
    mod.optimize()
    statut = statut_gurobi(mod)

    if statut == "infaisable":
        return {"statut": statut, "objectif": None, "nb_variables": mod.NumVars,
                "nb_contraintes": mod.NumConstrs, "indicateurs": {},
                "sorties": {"ventes.csv": vide("ventes.csv"), "manques.csv": vide("manques.csv")}}

    # --- Sorties au format du contrat ---------------------------------------------
    lignes = []
    for (p, f, m, t), var in v.items():
        if var.X > EPS:
            lignes.append({"id_produit": p, "id_format": f, "id_marche": m, "semaine": t,
                           "volume_t": round(var.X, 6), "recette_dt": round(var.X * prix[(p, f, m)], 2)})
    ventes = pd.DataFrame(lignes, columns=["id_produit", "id_format", "id_marche", "semaine",
                                           "volume_t", "recette_dt"])
    manques = pd.DataFrame(
        [{"id_marche": m, "semaine": t, "manque_t": round(sl[m, t].X, 6) if sl[m, t].X > EPS else 0.0}
         for m in marche_ids for t in semaines],
        columns=["id_marche", "semaine", "manque_t"])

    recette = float(ventes["recette_dt"].sum())
    transport_total = sum(var.X * transport[m] for (p, f, m, t), var in v.items())
    contrats = [(m, t) for m in marche_ids for t in semaines if contrat[m] > 0]
    honores = sum(1 for m, t in contrats if sl[m, t].X <= EPS)
    indicateurs = {
        "recette_dt": round(recette, 2),
        "marge_dt": round(recette - transport_total, 2),
        "volume_vendu_t": round(float(ventes["volume_t"].sum()), 3),
        "manque_total_t": round(float(manques["manque_t"].sum()), 6),
        "contrats_honores": honores,
        "contrats_total": len(contrats),
        "ventes_par_marche_t": {m: round(float(g["volume_t"].sum()), 3)
                                for m, g in ventes.groupby("id_marche")},
    }
    return {"statut": statut, "objectif": mod.ObjVal, "nb_variables": mod.NumVars,
            "nb_contraintes": mod.NumConstrs, "indicateurs": indicateurs,
            "sorties": {"ventes.csv": ventes, "manques.csv": manques}}


def run(scenario: str = "reference", params: dict | None = None) -> dict:
    """Lit les entrées, résout, écrit les sorties et metrics.json. Renvoie le contenu de metrics.json."""
    params = params or load_params()
    debut = time.perf_counter()

    donnees = {
        "conditionnement": read_input("conditionnement.csv", scenario),
        "marches": read_data("marches.csv"),
        "prix_marches": read_data("prix_marches.csv"),
        "produits": read_data("produits.csv"),
    }
    res = resoudre(donnees, params)

    for fichier in SORTIES:
        write_output(res["sorties"].get(fichier, vide(fichier)), fichier, scenario=scenario)
    return write_metrics(
        MODULE, res["statut"], res["objectif"], time.perf_counter() - debut,
        res["nb_variables"], res["nb_contraintes"], res["indicateurs"],
        hypotheses=["prix fixes quel que soit le volume vendu",
                    "stock d'une semaine à l'autre autorisé (coût de stock par tonne et par semaine)",
                    "le manque sur contrat est une variable d'écart pénalisée (boucle 1)"],
        scenario=scenario)


if __name__ == "__main__":
    print(run())