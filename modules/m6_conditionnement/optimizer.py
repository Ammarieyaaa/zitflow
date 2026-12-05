"""M6 – Conditionnement (PLM)

Responsable : Membre 6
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

from common.io import (distance_km, load_params, parametrer_gurobi, read_data, read_input,  # noqa: F401
                       statut_gurobi, vide, write_metrics, write_output)

MODULE = "M6"
SORTIES = ['conditionnement.csv', 'lignes_format.csv']


def resoudre(donnees: dict, params: dict) -> dict:
    """Construit et résout le modèle PLM sur des données déjà chargées.

    Séparée de run() pour pouvoir écrire le test à la main (tests/test_m6.py) sur de petites données.

    donnees : {"produits_finis": DataFrame, "formats": DataFrame, "lignes": DataFrame (lignes_conditionnement.csv), "objectifs": {id_format: t/semaine}}
    Renvoie : {"statut": "optimal" | "faisable" | "infaisable", "objectif": float | None,
               "nb_variables": int, "nb_contraintes": int, "indicateurs": dict,
               "sorties": {nom_fichier: DataFrame aux colonnes du contrat}}
    """
    # TODO 2 – Modéliser (voir README.md) :
    #   import gurobipy as gp ; from gurobipy import GRB
    #   m = gp.Model("M6") ; parametrer_gurobi(m, params)
    #   variables : b_pft ≥ 0 volume conditionné ; z_lft ∈ {0,1} la ligne l est réglée sur le format f ; m_ft ≥ 0 manque par rapport à l'objectif.
    #   objectif  : Min Σ e_f·b_pft + G·Σ z_lft + μ·Σ m_ft
    #   contraintes (1) à (5) de la fiche
    # TODO 3 – Résoudre : m.optimize() ; statut = statut_gurobi(m)
    #   si infaisable : sorties vides avec les bonnes colonnes -> vide("fichier.csv")
    #   sinon : construire chaque DataFrame de sortie (colonnes exactes de common/contract.py)
    raise NotImplementedError("M6 pas encore implémenté (Membre 6)")


def run(scenario: str = "reference", params: dict | None = None) -> dict:
    """Lit les entrées, résout, écrit les sorties et metrics.json. Renvoie le contenu de metrics.json."""
    params = params or load_params()
    debut = time.perf_counter()

    # TODO 1 – Lire les entrées :
    #   produits_finis = read_input("produits_finis.csv", scenario) ; objectifs calculés depuis read_data("marches.csv")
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
    raise NotImplementedError("M6 pas encore implémenté (Membre 6)")


if __name__ == "__main__":
    print(run())
