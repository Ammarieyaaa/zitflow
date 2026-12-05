"""Test à la main de M9 (fiche de la partie E), écrit en pytest.

Retirer @pytest.mark.skip quand resoudre() est implémentée. Responsable : Membre 9.
"""
import pandas as pd  # noqa: F401
import pytest

from common.io import load_params, read_data  # noqa: F401
from modules.m9_tournees.optimizer import resoudre

@pytest.mark.skip(reason="module pas encore implémenté")
def test_m9_test_a_la_main():
    clients = pd.DataFrame({"id_client": ["C01", "C02", "C03"], "nom": ["A", "B", "C"], "lat": [0.0] * 3,
                            "lon": [0.0] * 3, "part_demande": [1 / 3] * 3, "debut_min": [0] * 3,
                            "fin_min": [720] * 3})
    pos = {"S04": 0, "C01": 10, "C02": 20, "C03": 30}  # une ligne droite depuis le dépôt
    distances = {(i, j): abs(pos[i] - pos[j]) for i in pos for j in pos if i != j}
    params = load_params()
    params.update(camions=1)
    res = resoudre({"clients": clients, "demande_t": 6.0, "distances": distances, "semaine": 1}, params)
    assert res["sorties"]["tournees.csv"]["distance_km"].sum() == pytest.approx(60)
    assert res["objectif"] == pytest.approx(72)
