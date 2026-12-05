"""M5 – Mélange des huiles (PL)

Responsable : Membre 5
Type        : PL
Entrées     : production.csv (M3), data/produits.csv, data/qualites.csv, sites (distance à l'usine de Sousse, S04), data/parametres.json
Sorties     : melange.csv, produits_finis.csv, metrics.json
              -> outputs/<scenario>/m5_melange/
Fiche       : partie E du PDF (docs/ZitFlow_Document_Detaille.pdf) et modules/m5_melange/README.md

Lancer seul : python -m modules.m5_melange.optimizer     (avec les mocks ou les vraies sorties, < 60 s)
Signature   : run(scenario="reference", params=None) -> dict
              (décision du groupe : remplace la signature de la partie B4 du PDF)

Règles : aucune valeur numérique en dur (tout vient de data/ ou de params) ;
         TOUJOURS écrire metrics.json, même si le modèle est infaisable.
"""
from __future__ import annotations

import time

from common.io import (distance_km, load_params, parametrer_gurobi, read_data, read_input,  # noqa: F401
                       statut_gurobi, vide, write_metrics, write_output)

MODULE = "M5"
SORTIES = ['melange.csv', 'produits_finis.csv']


def resoudre(donnees: dict, params: dict) -> dict:
    """Construit et résout le modèle PL sur des données déjà chargées.

    Séparée de run() pour pouvoir écrire le test à la main (tests/test_m5.py) sur de petites données.

    donnees : {"production": DataFrame (colonnes de production.csv), "qualites": DataFrame, "produits": DataFrame, "distances_usine": {id_site: km}}
    Renvoie : {"statut": "optimal" | "faisable" | "infaisable", "objectif": float | None,
               "nb_variables": int, "nb_contraintes": int, "indicateurs": dict,
               "sorties": {nom_fichier: DataFrame aux colonnes du contrat}}
    """
    # TODO 2 – Modéliser (voir README.md) :
    #   import gurobipy as gp ; from gurobipy import GRB
    #   m = gp.Model("M5") ; parametrer_gurobi(m, params)
    #   variables : x_sqpt ≥ 0 tonnes de qualité q de l'huilerie s mises dans le produit p la semaine t.
    #   objectif  : Max Σ (π_p − c·δ_s)·x_sqpt
    #   contraintes (1) à (2) de la fiche
    # TODO 3 – Résoudre : m.optimize() ; statut = statut_gurobi(m)
    #   si infaisable : sorties vides avec les bonnes colonnes -> vide("fichier.csv")
    #   sinon : construire chaque DataFrame de sortie (colonnes exactes de common/contract.py)
    raise NotImplementedError("M5 pas encore implémenté (Membre 5)")


def run(scenario: str = "reference", params: dict | None = None) -> dict:
    """Lit les entrées, résout, écrit les sorties et metrics.json. Renvoie le contenu de metrics.json."""
    params = params or load_params()
    debut = time.perf_counter()

    # TODO 1 – Lire les entrées :
    #   production = read_input("production.csv", scenario) ; huileries = read_input("huileries_ouvertes.csv", scenario) pour les coordonnées ; usine = params["usine"]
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
    raise NotImplementedError("M5 pas encore implémenté (Membre 5)")


if __name__ == "__main__":
    print(run())
