"""Test à la main de M4 (fiche de la partie E), écrit en pytest.

Retirer @pytest.mark.skip quand resoudre() est implémentée. Responsable : Membre 4.
"""
import pandas as pd  # noqa: F401
import pytest

from common.io import load_params, read_data  # noqa: F401
from modules.m4_personnel.optimizer import resoudre

def test_m4_test_a_la_main():
    production = pd.DataFrame({"id_site": ["S01"], "semaine": [1], "olives_fraiches_t": [100.0],
                               "olives_stockees_t": [0.0], "lignes_lancees": [2], "huile_Q1_t": [11.0],
                               "huile_Q2_t": [6.0], "huile_Q3_t": [3.0]})
    huileries = pd.DataFrame({"id_site": ["S01"], "ville": ["A"], "lat": [0.0], "lon": [0.0],
                              "capacite_t_jour": [120], "nb_lignes": [2], "cout_fixe_dt": [0]})
    params = load_params()
    params.update(pool_saisonniers=10, interim_max=6, permanents=10)
    res = resoudre({"production": production, "huileries": huileries}, params)
    ligne = res["sorties"]["personnel.csv"].iloc[0]
    assert ligne["postes_requis"] == 24
    assert ligne["saisonniers"] == 10
    assert ligne["interimaires"] == 4
    assert ligne["postes_non_couverts"] == 0
    assert res["objectif"] == pytest.approx(2473.52)


def test_m4_manque_et_lignes_max():
    """Cas de manque : 5 candidats saisonniers seulement -> 3 postes vides, lignes_max = floor(21/12) = 1."""
    production = pd.DataFrame({"id_site": ["S01"], "semaine": [1], "olives_fraiches_t": [100.0],
                               "olives_stockees_t": [0.0], "lignes_lancees": [2], "huile_Q1_t": [11.0],
                               "huile_Q2_t": [6.0], "huile_Q3_t": [3.0]})
    huileries = pd.DataFrame({"id_site": ["S01"], "ville": ["A"], "lat": [0.0], "lon": [0.0],
                              "capacite_t_jour": [120], "nb_lignes": [2], "cout_fixe_dt": [0]})
    params = load_params()
    params.update(pool_saisonniers=5, interim_max=6, permanents=10)
    res = resoudre({"production": production, "huileries": huileries}, params)
    ligne = res["sorties"]["personnel.csv"].iloc[0]
    assert (ligne["saisonniers"], ligne["interimaires"], ligne["postes_non_couverts"]) == (5, 6, 3)
    assert ligne["lignes_max"] == 1
