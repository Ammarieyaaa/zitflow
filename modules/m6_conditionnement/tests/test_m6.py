"""Test à la main de M6 (fiche de la partie E), écrit en pytest.

Retirer @pytest.mark.skip quand resoudre() est implémentée. Responsable : Membre 6.
"""
import pandas as pd  # noqa: F401
import pytest

from common.io import load_params, read_data  # noqa: F401
from modules.m6_conditionnement.optimizer import resoudre

@pytest.mark.skip(reason="module pas encore implémenté")
def test_m6_test_a_la_main():
    finis = pd.DataFrame({"id_produit": ["EV"], "semaine": [1], "volume_t": [200.0], "acidite_pct": [0.6]})
    donnees = {"produits_finis": finis, "formats": read_data("formats.csv"),
               "lignes": read_data("lignes_conditionnement.csv"), "objectifs": {"BT": 160.0, "BD": 0.0}}
    res = resoudre(donnees, load_params())
    cond = res["sorties"]["conditionnement.csv"].set_index("id_format")["volume_t"]
    assert cond["BT"] == pytest.approx(120)
    assert cond.get("BD", 0.0) == pytest.approx(0)
    assert cond["VR"] == pytest.approx(80)
    lignes = res["sorties"]["lignes_format.csv"].set_index("id_ligne")["id_format"]
    assert lignes["LC1"] == "BT"
