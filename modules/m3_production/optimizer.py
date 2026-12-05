"""M3 – Planification de la production (PLM)

Responsable : Membre 3
Type        : PLM
Entrées     : collecte.csv (M2), huileries_ouvertes.csv (M1), personnel.csv (lignes_max, boucle 2), data/qualites.csv, data/produits.csv, data/parametres.json
Sorties     : production.csv, metrics.json
              -> outputs/<scenario>/m3_production/
Fiche       : partie E du PDF (docs/ZitFlow_Document_Detaille.pdf) et modules/m3_production/README.md

Lancer seul : python -m modules.m3_production.optimizer     (avec les mocks ou les vraies sorties, < 60 s)
Signature   : run(scenario="reference", params=None) -> dict
              (décision du groupe : remplace la signature de la partie B4 du PDF)

Règles : aucune valeur numérique en dur (tout vient de data/ ou de params) ;
         TOUJOURS écrire metrics.json, même si le modèle est infaisable.
"""
from __future__ import annotations

import time

from common.io import (distance_km, load_params, parametrer_gurobi, read_data, read_input,  # noqa: F401
                       statut_gurobi, vide, write_metrics, write_output)

MODULE = "M3"
SORTIES = ['production.csv']


def resoudre(donnees: dict, params: dict) -> dict:
    """Construit et résout le modèle PLM sur des données déjà chargées.

    Séparée de run() pour pouvoir écrire le test à la main (tests/test_m3.py) sur de petites données.

    donnees : {"collecte": DataFrame (colonnes de collecte.csv), "huileries": DataFrame (huileries_ouvertes.csv), "qualites": DataFrame, "produits": DataFrame, "lignes_max": {(id_site, semaine): W} ou None, "semaines": [1, ..., 6]}
    Renvoie : {"statut": "optimal" | "faisable" | "infaisable", "objectif": float | None,
               "nb_variables": int, "nb_contraintes": int, "indicateurs": dict,
               "sorties": {nom_fichier: DataFrame aux colonnes du contrat}}
    """
    # TODO 2 – Modéliser (voir README.md) :
    #   import gurobipy as gp ; from gurobipy import GRB
    #   m = gp.Model("M3") ; parametrer_gurobi(m, params)
    #   variables : P0_st ≥ 0 olives triturées fraîches ; P1_st ≥ 0 olives stockées triturées ; S_st ≥ 0 olives mises en stock ; w_st ∈ {0, 1, 2} entier, lignes lancées.
    #   objectif  : Min Σ (K·w_st + c·(P0_st + P1_st) + h·S_st) − Σ_q v_q·ρ·(α0_q·P0_st + α1_q·P1_st)
    #   contraintes (1) à (5) de la fiche
    # TODO 3 – Résoudre : m.optimize() ; statut = statut_gurobi(m)
    #   si infaisable : sorties vides avec les bonnes colonnes -> vide("fichier.csv")
    #   sinon : construire chaque DataFrame de sortie (colonnes exactes de common/contract.py)
    raise NotImplementedError("M3 pas encore implémenté (Membre 3)")


def run(scenario: str = "reference", params: dict | None = None) -> dict:
    """Lit les entrées, résout, écrit les sorties et metrics.json. Renvoie le contenu de metrics.json."""
    params = params or load_params()
    debut = time.perf_counter()

    # TODO 1 – Lire les entrées :
    #   collecte = read_input("collecte.csv", scenario) ; huileries = read_input("huileries_ouvertes.csv", scenario) ; lignes_max depuis personnel.csv si la boucle 2 l'a écrit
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
    raise NotImplementedError("M3 pas encore implémenté (Membre 3)")


if __name__ == "__main__":
    print(run())
