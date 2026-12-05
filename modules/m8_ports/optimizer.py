"""M8 – Ports et chemins d'export (PLNE)

Responsable : Membre 8
Type        : PLNE
Entrées     : ventes.csv (M7), data/noeuds.csv, data/arcs_routiers.csv, data/ports.csv, data/fret.csv, data/parametres.json
Sorties     : routes_export.csv, metrics.json
              -> outputs/<scenario>/m8_ports/
Fiche       : partie E du PDF (docs/ZitFlow_Document_Detaille.pdf) et modules/m8_ports/README.md

Lancer seul : python -m modules.m8_ports.optimizer     (avec les mocks ou les vraies sorties, < 60 s)
Signature   : run(scenario="reference", params=None) -> dict
              (décision du groupe : remplace la signature de la partie B4 du PDF)

Règles : aucune valeur numérique en dur (tout vient de data/ ou de params) ;
         TOUJOURS écrire metrics.json, même si le modèle est infaisable.
"""
from __future__ import annotations

import time

from common.io import (distance_km, load_params, parametrer_gurobi, read_data, read_input,  # noqa: F401
                       statut_gurobi, vide, write_metrics, write_output)

MODULE = "M8"
SORTIES = ['routes_export.csv']


def resoudre(donnees: dict, params: dict) -> dict:
    """Construit et résout le modèle PLNE sur des données déjà chargées.

    Séparée de run() pour pouvoir écrire le test à la main (tests/test_m8.py) sur de petites données.

    donnees : {"ventes": DataFrame (colonnes de ventes.csv), "noeuds": DataFrame, "arcs": DataFrame (arcs_routiers.csv), "ports": DataFrame, "fret": DataFrame}
    Renvoie : {"statut": "optimal" | "faisable" | "infaisable", "objectif": float | None,
               "nb_variables": int, "nb_contraintes": int, "indicateurs": dict,
               "sorties": {nom_fichier: DataFrame aux colonnes du contrat}}
    """
    # TODO 2 – Modéliser (voir README.md) :
    #   import gurobipy as gp ; from gurobipy import GRB
    #   m = gp.Model("M8") ; parametrer_gurobi(m, params)
    #   variables : x_ijkt ∈ {0,1} l'arc (i,j) est utilisé pour le marché k ; y_kpt ∈ {0,1} le port p est choisi pour k.
    #   objectif  : Min Σ c·d_ij·V_kt·x_ijkt + Σ (φ_p + ψ_pk)·V_kt·y_kpt
    #   contraintes (1) à (3) de la fiche
    # TODO 3 – Résoudre : m.optimize() ; statut = statut_gurobi(m)
    #   si infaisable : sorties vides avec les bonnes colonnes -> vide("fichier.csv")
    #   sinon : construire chaque DataFrame de sortie (colonnes exactes de common/contract.py)
    raise NotImplementedError("M8 pas encore implémenté (Membre 8)")


def run(scenario: str = "reference", params: dict | None = None) -> dict:
    """Lit les entrées, résout, écrit les sorties et metrics.json. Renvoie le contenu de metrics.json."""
    params = params or load_params()
    debut = time.perf_counter()

    # TODO 1 – Lire les entrées :
    #   ventes = read_input("ventes.csv", scenario) (marchés ≠ TN) ; read_data("noeuds.csv"), ("arcs_routiers.csv"), ("ports.csv"), ("fret.csv")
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
    raise NotImplementedError("M8 pas encore implémenté (Membre 8)")


if __name__ == "__main__":
    print(run())
