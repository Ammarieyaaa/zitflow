"""Test à la main de M5 (fiche de la partie E), écrit en pytest.

Retirer @pytest.mark.skip quand resoudre() est implémentée. Responsable : Membre 5.
"""
import pandas as pd  # noqa: F401
import pytest

from common.io import load_params, read_data  # noqa: F401
from modules.m5_melange.optimizer import resoudre

@pytest.mark.skip(reason="module pas encore implémenté")
def test_m5_test_a_la_main():
    production = pd.DataFrame({"id_site": ["S01"], "semaine": [1], "olives_fraiches_t": [125.0],
                               "olives_stockees_t": [0.0], "lignes_lancees": [1], "huile_Q1_t": [10.0],
                               "huile_Q2_t": [15.0], "huile_Q3_t": [0.0]})
    donnees = {"production": production, "qualites": read_data("qualites.csv"),
               "produits": read_data("produits.csv"), "distances_usine": {"S01": 0.0}}
    res = resoudre(donnees, load_params())
    finis = res["sorties"]["produits_finis.csv"].set_index("id_produit")["volume_t"]
    assert finis["EV"] == pytest.approx(20)
    assert finis["V"] == pytest.approx(5)
