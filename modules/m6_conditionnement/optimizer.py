"""M6 – Conditionnement (PLM)

Responsable : Membre 6 (Maram Saidani)
Type        : PLM
Entrées     : produits_finis.csv (M5), data/formats.csv, data/lignes_conditionnement.csv, data/marches.csv (objectifs par format), data/parametres.json
Sorties     : conditionnement.csv, lignes_format.csv, metrics.json
              -> outputs/<scenario>/m6_conditionnement/
Fiche       : partie E du PDF (docs/ZitFlow_Document_Detaille.pdf) et modules/m6_conditionnement/README.md

Lancer seul : python -m modules.m6_conditionnement.optimizer     (avec les mocks ou les vraies sorties, < 60 s)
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

MODULE = "M6"
SORTIES = ['conditionnement.csv', 'lignes_format.csv']

SEUIL = 1e-6  # en dessous, on considère que le volume est nul


def resoudre(donnees: dict, params: dict) -> dict:
    """Construit et résout le modèle PLM sur des données déjà chargées.

    Séparée de run() pour pouvoir écrire le test à la main (tests/test_m6.py) sur de petites données.

    donnees : {"produits_finis": DataFrame, "formats": DataFrame, "lignes": DataFrame (lignes_conditionnement.csv), "objectifs": {id_format: t/semaine}}
    Renvoie : {"statut": "optimal" | "faisable" | "infaisable", "objectif": float | None,
               "nb_variables": int, "nb_contraintes": int, "indicateurs": dict,
               "sorties": {nom_fichier: DataFrame aux colonnes du contrat}}
    """
    import gurobipy as gp
    from gurobipy import GRB

    finis = donnees["produits_finis"]
    formats = donnees["formats"]
    lignes = donnees["lignes"]
    objectifs = donnees["objectifs"]

    # ---------------- Ensembles ----------------
    P = sorted(finis["id_produit"].unique())               # produits (EV, V, VC...)
    F = list(formats["id_format"])                         # formats (BT, BD, VR)
    L = list(lignes["id_ligne"])                           # lignes (LC1, LC2)
    T = sorted(int(t) for t in finis["semaine"].unique())  # semaines

    # ---------------- Paramètres ----------------
    V = {(r.id_produit, int(r.semaine)): float(r.volume_t) for r in finis.itertuples()}   # V_pt
    e = dict(zip(formats["id_format"], formats["cout_emballage_dt_t"]))                   # e_f
    cap = dict(zip(lignes["id_ligne"], lignes["capacite_t_sem"]))                         # C_l
    # sait = (ligne, format) que la ligne sait faire (ex. LC1 sait BT et BD, LC2 sait BD)
    sait = {(r.id_ligne, f) for r in lignes.itertuples() for f in str(r.formats).split(";")}
    Fl = sorted({f for (_, f) in sait})                    # formats qui passent par une ligne (BT, BD). Le vrac n'en a pas besoin.
    G = params["cout_changement_format_dt"]                # G = coût de réglage d'une ligne
    mu = params["penalite_format_manque_dt_t"]             # mu = pénalité par tonne manquante

    # ---------------- Modèle ----------------
    m = gp.Model("M6")
    parametrer_gurobi(m, params)

    # b[p,f,t] : tonnes du produit p mises au format f la semaine t
    b = m.addVars(P, F, T, lb=0.0, name="b")
    # z[l,f,t] : 1 si la ligne l est réglée sur le format f la semaine t (seulement si la ligne sait le faire -> contrainte 4)
    z = m.addVars([(l, f, t) for (l, f) in sorted(sait) for t in T], vtype=GRB.BINARY, name="z")
    # man[f,t] : tonnes manquantes par rapport à l'objectif du format f
    man = m.addVars(Fl, T, lb=0.0, name="man")

    # Objectif : coût d'emballage + coût de réglage des lignes + pénalité des manques
    m.setObjective(
        gp.quicksum(e[f] * b[p, f, t] for p in P for f in F for t in T)
        + G * gp.quicksum(z[k] for k in z.keys())
        + mu * gp.quicksum(man[k] for k in man.keys()),
        GRB.MINIMIZE)

    # (1) Tout le produit est conditionné (quelque part : bouteille, bidon ou vrac)
    for p in P:
        for t in T:
            m.addConstr(gp.quicksum(b[p, f, t] for f in F) == V.get((p, t), 0.0), name=f"c1_{p}_{t}")

    for f in Fl:
        for t in T:
            # (2) On ne dépasse pas la capacité des lignes RÉGLÉES sur ce format
            m.addConstr(gp.quicksum(b[p, f, t] for p in P)
                        <= gp.quicksum(cap[l] * z[l, f, t] for l in L if (l, f) in sait),
                        name=f"c2_{f}_{t}")
            # (3) Volume du format + manque >= objectif du format
            m.addConstr(gp.quicksum(b[p, f, t] for p in P) + man[f, t] >= objectifs.get(f, 0.0),
                        name=f"c3_{f}_{t}")

    # (4) Une ligne = au maximum un format par semaine
    for l in L:
        for t in T:
            m.addConstr(gp.quicksum(z[l, f, t] for f in Fl if (l, f) in sait) <= 1, name=f"c4_{l}_{t}")

    # (5) La vierge courante (VC) part en vrac : ni bouteille ni bidon
    if "VC" in P:
        for f in Fl:
            for t in T:
                m.addConstr(b["VC", f, t] == 0, name=f"c5_{f}_{t}")

    m.update()
    nb_var, nb_con = m.NumVars, m.NumConstrs

    # ---------------- Résolution ----------------
    m.optimize()
    statut = statut_gurobi(m)

    if statut == "infaisable":
        return {"statut": statut, "objectif": None, "nb_variables": nb_var, "nb_contraintes": nb_con,
                "indicateurs": {},
                "sorties": {f: vide(f) for f in ("conditionnement.csv", "lignes_format.csv")}}

    # ---------------- Sorties ----------------
    cond = pd.DataFrame(
        [{"id_produit": p, "id_format": f, "semaine": t, "volume_t": round(b[p, f, t].X, 3)}
         for p in P for f in F for t in T if b[p, f, t].X > SEUIL],
        columns=["id_produit", "id_format", "semaine", "volume_t"])
    lf = pd.DataFrame(
        [{"id_ligne": l, "semaine": t, "id_format": f}
         for (l, f, t) in z.keys() if z[l, f, t].X > 0.5],
        columns=["id_ligne", "semaine", "id_format"]).sort_values(["semaine", "id_ligne"]).reset_index(drop=True)

    manque_par_format = {f: sum(man[f, t].X for t in T) for f in Fl}
    indicateurs = {f"manque_{f}_t": round(v, 3) for f, v in manque_par_format.items()}
    indicateurs["bouteilles_manquantes_t"] = round(manque_par_format.get("BT", 0.0), 3)
    indicateurs["manque_total_t"] = round(sum(manque_par_format.values()), 3)
    indicateurs["nb_changements_format"] = int(lf.shape[0])

    return {"statut": statut, "objectif": m.ObjVal, "nb_variables": nb_var, "nb_contraintes": nb_con,
            "indicateurs": indicateurs,
            "sorties": {"conditionnement.csv": cond, "lignes_format.csv": lf}}


def run(scenario: str = "reference", params: dict | None = None) -> dict:
    """Lit les entrées, résout, écrit les sorties et metrics.json. Renvoie le contenu de metrics.json."""
    params = params or load_params()
    debut = time.perf_counter()

    # 1. Lire les entrées (M5 ou son mock, puis data/)
    produits_finis = read_input("produits_finis.csv", scenario)
    formats = read_data("formats.csv")
    lignes = read_data("lignes_conditionnement.csv")
    marches = read_data("marches.csv")

    # Objectif d'un format = somme des demandes des marchés qui l'acceptent,
    # pour les formats qui passent par une ligne (bouteille, bidon). Le vrac n'a pas d'objectif.
    formats_de_ligne = {f for x in lignes["formats"] for f in str(x).split(";")}
    objectifs: dict[str, float] = {}
    for r in marches.itertuples():
        for f in str(r.formats).split(";"):
            if f in formats_de_ligne:
                objectifs[f] = objectifs.get(f, 0.0) + float(r.demande_t_sem)

    donnees = {"produits_finis": produits_finis, "formats": formats, "lignes": lignes, "objectifs": objectifs}

    # 2 et 3. Modéliser et résoudre
    res = resoudre(donnees, params)

    # 4. Écrire les sorties, puis metrics.json (TOUJOURS, même si infaisable)
    for fichier in SORTIES:
        write_output(res["sorties"].get(fichier, vide(fichier)), fichier, scenario=scenario)
    return write_metrics(MODULE, res["statut"], res["objectif"], time.perf_counter() - debut,
                         res["nb_variables"], res["nb_contraintes"], res["indicateurs"],
                         hypotheses=[
                             "objectif d'un format = somme des demandes (t/semaine) des marchés qui l'acceptent",
                             "la vierge courante (VC) part toujours en vrac",
                             "une ligne ne peut être réglée que sur un seul format par semaine",
                             "le vrac n'a pas besoin de ligne (capacité non limitée)",
                         ],
                         scenario=scenario)


if __name__ == "__main__":
    print(run())
