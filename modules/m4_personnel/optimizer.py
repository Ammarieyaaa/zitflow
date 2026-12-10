"""M4 – Planning du personnel (PLNE)

Responsable : Membre 4
Type        : PLNE
Entrées     : production.csv (lignes_lancees, M3), huileries_ouvertes.csv (M1), data/parametres.json
Sorties     : personnel.csv, metrics.json
              -> outputs/<scenario>/m4_personnel/
Fiche       : partie E du PDF (docs/ZitFlow_Document_Detaille.pdf) et modules/m4_personnel/README.md

Lancer seul : python -m modules.m4_personnel.optimizer     (avec les mocks ou les vraies sorties, < 60 s)
Signature   : run(scenario="reference", params=None) -> dict
              (décision du groupe : remplace la signature de la partie B4 du PDF)

Le modèle en mots (pour chaque huilerie s et chaque semaine t) :
    besoin      = postes par ligne (12) × lignes lancées par M3
    on couvre ce besoin avec, dans l'ordre du moins cher au plus cher :
      les permanents (déjà payés), les saisonniers (salaire minimum agricole, SMAG),
      les intérimaires (agence, plus cher) ; ce qui reste devient « postes non couverts »,
      très pénalisés pour que le solveur ne les utilise qu'en dernier recours.

    Min  Σ jours × (salaire_saisonnier × saisonniers + cout_interimaire × interimaires)
         + penalite × postes_non_couverts
    (1)  permanents + saisonniers + interimaires + non_couverts ≥ besoin
    (2)  saisonniers ≤ candidats saisonniers disponibles (pool)
    (3)  interimaires ≤ intérimaires disponibles à l'agence

Règles : aucune valeur numérique en dur (tout vient de data/ ou de params) ;
         TOUJOURS écrire metrics.json, même si le modèle est infaisable.
"""
from __future__ import annotations

import math
import time

import pandas as pd

from common.io import (load_params, parametrer_gurobi, read_input, statut_gurobi,  # noqa: F401
                       vide, write_metrics, write_output)

MODULE = "M4"
SORTIES = ['personnel.csv']
COLONNES = ["id_site", "semaine", "postes_requis", "permanents", "saisonniers", "interimaires",
            "postes_non_couverts", "lignes_max"]


def lire_parametres(params: dict) -> dict:
    """Les paramètres du modèle, avec des noms lisibles (clés de data/parametres.json entre crochets)."""
    return {
        "postes_par_ligne": int(params["postes_par_ligne_jour"]),        # 4 ouvriers × 3 équipes de 8 h
        "permanents": int(params["permanents"]),                        # déjà employés, par huilerie
        "candidats_saisonniers": int(params["pool_saisonniers"]),       # « pool » : saisonniers disponibles
        "interimaires_max": int(params["interim_max"]),                 # disponibles à l'agence d'intérim
        "salaire_saisonnier_jour": float(params["smag_dt_jour"]),       # SMAG (DT/jour)
        "cout_interimaire_jour": float(params["interim_dt_jour"]),      # DT/jour, agence comprise
        "penalite_poste_vide": float(params["penalite_poste_non_couvert"]),  # coût fictif (DT/poste)
        "jours": int(params["jours_semaine"]),                          # 7 jours par semaine
    }


def resoudre(donnees: dict, params: dict) -> dict:
    """Construit et résout le modèle PLNE sur des données déjà chargées.

    donnees : {"production": DataFrame (colonnes de production.csv), "huileries": DataFrame (huileries_ouvertes.csv)}
    Renvoie : {"statut", "objectif", "nb_variables", "nb_contraintes", "indicateurs", "sorties"}
    """
    import gurobipy as gp
    from gurobipy import GRB

    p = lire_parametres(params)
    huileries = donnees["huileries"]
    production = donnees["production"]

    # --- Ensembles : huileries ouvertes (M1) × semaines (M3) -------------------------
    sites = list(huileries["id_site"])
    nb_lignes = dict(zip(huileries["id_site"], huileries["nb_lignes"].astype(int)))
    semaines = sorted(int(t) for t in production["semaine"].unique())
    cases = [(s, t) for s in sites for t in semaines]

    # --- Besoin : postes à tenir par jour = postes par ligne × lignes lancées -------------
    lignes = {(r.id_site, int(r.semaine)): int(r.lignes_lancees) for r in production.itertuples()}
    besoin = {(s, t): p["postes_par_ligne"] * lignes.get((s, t), 0) for s, t in cases}

    # --- Modèle -------------------------------------------------------------------------
    m = gp.Model("M4")
    parametrer_gurobi(m, params)
    saisonniers = m.addVars(cases, vtype=GRB.INTEGER, lb=0, name="saisonniers")      # h_st
    interimaires = m.addVars(cases, vtype=GRB.INTEGER, lb=0, name="interimaires")    # i_st
    non_couverts = m.addVars(cases, vtype=GRB.INTEGER, lb=0, name="non_couverts")    # e_st

    for s, t in cases:
        # (1) chaque poste est tenu (permanent, saisonnier, intérimaire) ou compté comme non couvert
        m.addConstr(p["permanents"] + saisonniers[s, t] + interimaires[s, t] + non_couverts[s, t]
                    >= besoin[s, t], name=f"couverture_{s}_{t}")
        # (2) pas plus de saisonniers que de candidats
        m.addConstr(saisonniers[s, t] <= p["candidats_saisonniers"], name=f"pool_{s}_{t}")
        # (3) pas plus d'intérimaires que l'agence n'en a
        m.addConstr(interimaires[s, t] <= p["interimaires_max"], name=f"interim_{s}_{t}")

    m.setObjective(
        gp.quicksum(p["jours"] * (p["salaire_saisonnier_jour"] * saisonniers[c]
                                  + p["cout_interimaire_jour"] * interimaires[c])
                    + p["penalite_poste_vide"] * non_couverts[c] for c in cases),
        GRB.MINIMIZE)
    m.optimize()
    statut = statut_gurobi(m)

    if statut == "infaisable":
        return {"statut": statut, "objectif": None, "nb_variables": m.NumVars,
                "nb_contraintes": m.NumConstrs, "indicateurs": {},
                "sorties": {"personnel.csv": vide("personnel.csv")}}

    # --- Sortie personnel.csv (colonnes du contrat) ----------------------------------------
    rangs = []
    for s, t in cases:
        h, i, e = (round(v[s, t].X) for v in (saisonniers, interimaires, non_couverts))
        # Convention du groupe (common/contract.py → CONVENTIONS) : lu par M3 pour la boucle 2
        if e == 0:
            lignes_max = nb_lignes[s]
        else:
            lignes_max = min(nb_lignes[s], math.floor((p["permanents"] + h + i) / p["postes_par_ligne"]))
        rangs.append({"id_site": s, "semaine": t, "postes_requis": besoin[s, t],
                      "permanents": p["permanents"], "saisonniers": h, "interimaires": i,
                      "postes_non_couverts": e, "lignes_max": lignes_max})
    personnel = pd.DataFrame(rangs, columns=COLONNES)

    cout_saisonniers = p["jours"] * p["salaire_saisonnier_jour"] * personnel["saisonniers"].sum()
    cout_interimaires = p["jours"] * p["cout_interimaire_jour"] * personnel["interimaires"].sum()
    indicateurs = {
        "cout_salarial_dt": round(float(cout_saisonniers + cout_interimaires), 2),
        "cout_saisonniers_dt": round(float(cout_saisonniers), 2),
        "cout_interimaires_dt": round(float(cout_interimaires), 2),
        "penalite_postes_vides_dt": round(float(p["penalite_poste_vide"] * personnel["postes_non_couverts"].sum()), 2),
        "saisonniers_total": int(personnel["saisonniers"].sum()),
        "interimaires_total": int(personnel["interimaires"].sum()),
        "postes_non_couverts_total": int(personnel["postes_non_couverts"].sum()),
        "cases_en_manque": int((personnel["postes_non_couverts"] > 0).sum()),
    }
    return {"statut": statut, "objectif": round(m.ObjVal, 2), "nb_variables": m.NumVars,
            "nb_contraintes": m.NumConstrs, "indicateurs": indicateurs,
            "sorties": {"personnel.csv": personnel}}


def run(scenario: str = "reference", params: dict | None = None) -> dict:
    """Lit les entrées, résout, écrit les sorties et metrics.json. Renvoie le contenu de metrics.json."""
    params = params or load_params()
    debut = time.perf_counter()

    donnees = {"production": read_input("production.csv", scenario),
               "huileries": read_input("huileries_ouvertes.csv", scenario)}
    res = resoudre(donnees, params)

    for fichier in SORTIES:
        write_output(res["sorties"].get(fichier, vide(fichier)), fichier, scenario=scenario)
    return write_metrics(
        MODULE, res["statut"], res["objectif"], time.perf_counter() - debut,
        res["nb_variables"], res["nb_contraintes"], res["indicateurs"],
        hypotheses=["12 postes par ligne et par jour (4 ouvriers × 3 équipes de 8 h)",
                    "les permanents sont payés de toute façon : coût fixe, hors objectif",
                    "même nombre de candidats saisonniers chaque semaine et dans chaque huilerie",
                    "un poste non couvert est une variable d'écart pénalisée (déclenche la boucle 2)",
                    "pas de compétences ni de repos hebdomadaire (extensions possibles)"],
        scenario=scenario)


if __name__ == "__main__":
    print(run())
