"""Test à la main de M2 (fiche de la partie E), écrit en pytest.

Retirer @pytest.mark.skip quand resoudre() est implémentée. Responsable : Membre 2.
"""
import pandas as pd  # noqa: F401
import pytest

from common.io import load_params, read_data  # noqa: F401
from modules.m2_collecte.optimizer import resoudre

@pytest.mark.skip(reason="module pas encore implémenté")
def test_m2_test_a_la_main():
    recolte = pd.DataFrame({"id_zone": ["Z01"], "semaine": [1], "olives_t": [100.0]})
    huileries = pd.DataFrame({"id_site": ["S01", "S02"], "ville": ["A", "B"], "lat": [0.0, 0.0], "lon": [0.0, 0.0],
                              "capacite_t_jour": [60 / 7, 60 / 7], "nb_lignes": [2, 2], "cout_fixe_dt": [0, 0]})
    distances = {("Z01", "S01"): 10, ("Z01", "S02"): 20}
    res = resoudre({"recolte": recolte, "huileries": huileries, "distances": distances}, load_params())
    assert res["objectif"] == pytest.approx(168)
    c = res["sorties"]["collecte.csv"].set_index("id_site")["olives_t"]
    assert c["S01"] == pytest.approx(60)
    assert c["S02"] == pytest.approx(40)
    perdues = res["sorties"]["olives_perdues.csv"]
    assert perdues["olives_perdues_t"].sum() == pytest.approx(0)
