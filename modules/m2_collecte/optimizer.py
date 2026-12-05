"""M2 – Collecte des olives (PL)

Responsable : Membre 2
Type        : PL
Entrées     : data/recolte.csv, huileries_ouvertes.csv (M1), data/parametres.json
Sorties     : collecte.csv, olives_perdues.csv, metrics.json
              -> outputs/<scenario>/m2_collecte/
Fiche       : partie E du PDF (docs/ZitFlow_Document_Detaille.pdf) et modules/m2_collecte/README.md

Lancer seul : python -m modules.m2_collecte.optimizer     (avec les mocks ou les vraies sorties, < 60 s)
Signature   : run(scenario="reference", params=None) -> dict
              (décision du groupe : remplace la signature de la partie B4 du PDF)

Règles : aucune valeur numérique en dur (tout vient de data/ ou de params) ;
         TOUJOURS écrire metrics.json, même si le modèle est infaisable.
"""
from __future__ import annotations

import time

from common.io import (distance_km, load_params, parametrer_gurobi, read_data, read_input,  # noqa: F401
                       statut_gurobi, vide, write_metrics, write_output)

MODULE = "M2"
SORTIES = ['collecte.csv', 'olives_perdues.csv']


def resoudre(donnees: dict, params: dict) -> dict:
    """Construit et résout le modèle PL sur des données déjà chargées.

    Séparée de run() pour pouvoir écrire le test à la main (tests/test_m2.py) sur de petites données.

    donnees : {"recolte": DataFrame (colonnes de recolte.csv), "huileries": DataFrame (colonnes de huileries_ouvertes.csv), "distances": {(id_zone, id_site): km}}
    Renvoie : {"statut": "optimal" | "faisable" | "infaisable", "objectif": float | None,
               "nb_variables": int, "nb_contraintes": int, "indicateurs": dict,
               "sorties": {nom_fichier: DataFrame aux colonnes du contrat}}
    """
    # TODO 2 – Modéliser (voir README.md) :
    #   import gurobipy as gp ; from gurobipy import GRB
    #   m = gp.Model("M2") ; parametrer_gurobi(m, params)
    #   variables : f_zst ≥ 0 tonnes envoyées de z vers s la semaine t ; u_zt ≥ 0 olives non collectées (perdues).
    #   objectif  : Min Σ c·d_zs·f_zst + Σ π·u_zt
    #   contraintes (1) à (3) de la fiche
    # TODO 3 – Résoudre : m.optimize() ; statut = statut_gurobi(m)
    #   si infaisable : sorties vides avec les bonnes colonnes -> vide("fichier.csv")
    #   sinon : construire chaque DataFrame de sortie (colonnes exactes de common/contract.py)
    raise NotImplementedError("M2 pas encore implémenté (Membre 2)")


def run(scenario: str = "reference", params: dict | None = None) -> dict:
    """Lit les entrées, résout, écrit les sorties et metrics.json. Renvoie le contenu de metrics.json."""
    params = params or load_params()
    debut = time.perf_counter()

    # TODO 1 – Lire les entrées :
    #   recolte = read_data("recolte.csv") ; huileries = read_input("huileries_ouvertes.csv", scenario) ; zones pour les coordonnées
    #   (read_input lit outputs/<scenario>/ sinon les mocks ; read_data lit data/)
    #   donnees = {...}

    # TODO 2 et 3 – Modéliser et résoudre :
    #   res = resoudre(donnees, params)

    # TODO 4 – Écrire les sorties, puis metrics.json (TOUJOURS, même si infaisable) :
    #   for fichier in SORTIES:
    #       write_output(res["sorties"].get(fichier, vide(fichier)), fichier, scenario=scenario)
    #   return write_metrics(MODULE, res["statut"], res["objectif"], time.perf_counter() - debut,
    #                        res["nb_variables"], res["nb_contraintes"], res["indicateurs"],
    #                        hypotheses=[...], scenario=scenario)
    raise NotImplementedError("M2 pas encore implémenté (Membre 2)")


if __name__ == "__main__":
    print(run())
