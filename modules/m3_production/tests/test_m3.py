"""Test à la main de M3 (fiche de la partie E), écrit en pytest.

Retirer @pytest.mark.skip quand resoudre() est implémentée. Responsable : Membre 3.
"""
import pandas as pd  # noqa: F401
import pytest

from common.io import load_params, read_data  # noqa: F401
from modules.m3_production.optimizer import resoudre

@pytest.mark.skip(reason="module pas encore implémenté")
def test_m3_test_a_la_main():
    collecte = pd.DataFrame({"id_zone": ["Z01", "Z01"], "id_site": ["S01", "S01"], "semaine": [1, 2],
                             "olives_t": [100.0, 0.0]})
    huileries = pd.DataFrame({"id_site": ["S01"], "ville": ["A"], "lat": [0.0], "lon": [0.0],
                              "capacite_t_jour": [60 / 7], "nb_lignes": [1], "cout_fixe_dt": [0]})
    donnees = {"collecte": collecte, "huileries": huileries, "qualites": read_data("qualites.csv"),
               "produits": read_data("produits.csv"), "lignes_max": {("S01", 1): 1, ("S01", 2): 1},
               "semaines": [1, 2]}
    res = resoudre(donnees, load_params())
    prod = res["sorties"]["production.csv"].set_index("semaine")
    assert prod.at[1, "olives_fraiches_t"] == pytest.approx(60)
    assert list(prod["lignes_lancees"]) == [1, 1]
    huile = prod[["huile_Q1_t", "huile_Q2_t", "huile_Q3_t"]].sum(axis=1)
    assert huile[1] == pytest.approx(12)
    assert huile[2] == pytest.approx(8)
    assert prod.at[1, "huile_Q1_t"] == pytest.approx(6.6)
    assert prod.at[2, "huile_Q1_t"] == pytest.approx(2)
