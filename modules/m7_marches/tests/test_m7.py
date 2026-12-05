"""Test à la main de M7 (fiche de la partie E), écrit en pytest.

Retirer @pytest.mark.skip quand resoudre() est implémentée. Responsable : Membre 7.
"""
import pandas as pd  # noqa: F401
import pytest

from common.io import load_params, read_data  # noqa: F401
from modules.m7_marches.optimizer import resoudre

@pytest.mark.skip(reason="module pas encore implémenté")
def test_m7_test_a_la_main():
    cond = pd.DataFrame({"id_produit": ["EV"], "id_format": ["BT"], "semaine": [1], "volume_t": [100.0]})
    marches = pd.DataFrame({"id_marche": ["FR", "US"], "nom": ["France", "États-Unis"], "demande_t_sem": [50, 60],
                            "contrat_min_t_sem": [0, 30], "formats": ["BT", "BT"], "produits": ["EV", "EV"],
                            "transport_dt_t": [120, 260]})
    prix = pd.DataFrame({"id_marche": ["FR", "US"], "id_format": ["BT", "BT"], "prix_dt_t": [16500, 17000]})
    donnees = {"conditionnement": cond, "marches": marches, "prix_marches": prix, "produits": read_data("produits.csv")}
    res = resoudre(donnees, load_params())
    ventes = res["sorties"]["ventes.csv"].groupby("id_marche")["volume_t"].sum()
    assert ventes["US"] == pytest.approx(60)
    assert ventes["FR"] == pytest.approx(40)
    assert res["sorties"]["manques.csv"]["manque_t"].sum() == pytest.approx(0)
