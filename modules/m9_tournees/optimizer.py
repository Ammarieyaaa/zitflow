"""M9 – Tournées de livraison (PLNE)

Responsable : Membre 9
Type        : PLNE
Entrées     : ventes.csv (marché TN, M7), data/clients.csv, data/parametres.json
Sorties     : tournees.csv, metrics.json
              -> outputs/<scenario>/m9_tournees/
Fiche       : partie E du PDF (docs/ZitFlow_Document_Detaille.pdf) et modules/m9_tournees/README.md

Lancer seul : python -m modules.m9_tournees.optimizer     (avec les mocks ou les vraies sorties, < 60 s)
Signature   : run(scenario="reference", params=None) -> dict
              (décision du groupe : remplace la signature de la partie B4 du PDF)

Règles : aucune valeur numérique en dur (tout vient de data/ ou de params) ;
         TOUJOURS écrire metrics.json, même si le modèle est infaisable.
"""
from __future__ import annotations

import time

from common.io import (distance_km, load_params, parametrer_gurobi, read_data, read_input,  # noqa: F401
                       statut_gurobi, vide, write_metrics, write_output)

MODULE = "M9"
SORTIES = ['tournees.csv']


def resoudre(donnees: dict, params: dict) -> dict:
    """Construit et résout le modèle PLNE sur des données déjà chargées.

    Séparée de run() pour pouvoir écrire le test à la main (tests/test_m9.py) sur de petites données.

    donnees : {"clients": DataFrame (colonnes de clients.csv), "demande_t": ventes TN de la semaine (t), "distances": {(i, j): km} avec i, j ∈ {usine} ∪ clients, "semaine": int}
    Renvoie : {"statut": "optimal" | "faisable" | "infaisable", "objectif": float | None,
               "nb_variables": int, "nb_contraintes": int, "indicateurs": dict,
               "sorties": {nom_fichier: DataFrame aux colonnes du contrat}}
    """
    # TODO 2 – Modéliser (voir README.md) :
    #   import gurobipy as gp ; from gurobipy import GRB
    #   m = gp.Model("M9") ; parametrer_gurobi(m, params)
    #   variables : x_ijk ∈ {0,1} le camion k va de i à j ; y_ck ∈ {0,1} le client c est servi par k ; T_ik ≥ 0 heure d'arrivée (minutes depuis 6h).
    #   objectif  : Min Σ c·d_ij·x_ijk
    #   contraintes (1) à (6) de la fiche
    # TODO 3 – Résoudre : m.optimize() ; statut = statut_gurobi(m)
    #   si infaisable : sorties vides avec les bonnes colonnes -> vide("fichier.csv")
    #   sinon : construire chaque DataFrame de sortie (colonnes exactes de common/contract.py)
    raise NotImplementedError("M9 pas encore implémenté (Membre 9)")


def run(scenario: str = "reference", params: dict | None = None) -> dict:
    """Lit les entrées, résout, écrit les sorties et metrics.json. Renvoie le contenu de metrics.json."""
    params = params or load_params()
    debut = time.perf_counter()

    # TODO 1 – Lire les entrées :
    #   ventes = read_input("ventes.csv", scenario) filtré sur TN ; clients = read_data("clients.csv") ; distances avec distance_km() ; une résolution par semaine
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
    raise NotImplementedError("M9 pas encore implémenté (Membre 9)")


if __name__ == "__main__":
    print(run())
