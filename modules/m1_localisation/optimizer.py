"""M1 – Localisation des huileries (PLNE)

Responsable : Membre 1
Type        : PLNE
Entrées     : data/zones.csv (apport_t, lat, lon), data/sites_candidats.csv, data/parametres.json
Sorties     : huileries_ouvertes.csv, affectation_zones.csv, metrics.json
              -> outputs/<scenario>/m1_localisation/
Fiche       : partie E du PDF (docs/ZitFlow_Document_Detaille.pdf) et modules/m1_localisation/README.md

Lancer seul : python -m modules.m1_localisation.optimizer     (avec les mocks ou les vraies sorties, < 60 s)
Signature   : run(scenario="reference", params=None) -> dict
              (décision du groupe : remplace la signature de la partie B4 du PDF)

Règles : aucune valeur numérique en dur (tout vient de data/ ou de params) ;
         TOUJOURS écrire metrics.json, même si le modèle est infaisable.
"""
from __future__ import annotations

import time

from common.io import (distance_km, load_params, parametrer_gurobi, read_data, read_input,  # noqa: F401
                       statut_gurobi, vide, write_metrics, write_output)

MODULE = "M1"
SORTIES = ['huileries_ouvertes.csv', 'affectation_zones.csv']


def resoudre(donnees: dict, params: dict) -> dict:
    """Construit et résout le modèle PLNE sur des données déjà chargées.

    Séparée de run() pour pouvoir écrire le test à la main (tests/test_m1.py) sur de petites données.

    donnees : {"zones": DataFrame (colonnes de zones.csv), "sites": DataFrame (colonnes de sites_candidats.csv), "distances": {(id_zone, id_site): km}}
    Renvoie : {"statut": "optimal" | "faisable" | "infaisable", "objectif": float | None,
               "nb_variables": int, "nb_contraintes": int, "indicateurs": dict,
               "sorties": {nom_fichier: DataFrame aux colonnes du contrat}}
    """
    # TODO 2 – Modéliser (voir README.md) :
    #   import gurobipy as gp ; from gurobipy import GRB
    #   m = gp.Model("M1") ; parametrer_gurobi(m, params)
    #   variables : y_s ∈ {0,1} = 1 si le site s est ouvert ; a_zs ∈ {0,1} = 1 si la zone z est rattachée au site s.
    #   objectif  : Min Σ_s f_s·y_s + Σ_z Σ_s c·q_z·d_zs·a_zs
    #   contraintes (1) à (5) de la fiche
    # TODO 3 – Résoudre : m.optimize() ; statut = statut_gurobi(m)
    #   si infaisable : sorties vides avec les bonnes colonnes -> vide("fichier.csv")
    #   sinon : construire chaque DataFrame de sortie (colonnes exactes de common/contract.py)
    raise NotImplementedError("M1 pas encore implémenté (Membre 1)")


def run(scenario: str = "reference", params: dict | None = None) -> dict:
    """Lit les entrées, résout, écrit les sorties et metrics.json. Renvoie le contenu de metrics.json."""
    params = params or load_params()
    debut = time.perf_counter()

    # TODO 1 – Lire les entrées :
    #   zones = read_data("zones.csv") ; sites = read_data("sites_candidats.csv") ; distances avec distance_km()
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
    raise NotImplementedError("M1 pas encore implémenté (Membre 1)")


if __name__ == "__main__":
    print(run())
