"""Test à la main de M1 (fiche de la partie E), écrit en pytest.

Retirer @pytest.mark.skip quand resoudre() est implémentée. Responsable : Membre 1.
"""
import pandas as pd  # noqa: F401
import pytest

from common.io import load_params, read_data  # noqa: F401
from modules.m1_localisation.optimizer import resoudre

def _donnees(cout_fixe):
    zones = pd.DataFrame({"id_zone": ["Z01", "Z02"], "nom": ["A", "B"], "lat": [0.0, 0.0], "lon": [0.0, 0.0],
                          "prevision_olives_t": [10000, 10000], "apport_t": [100.0, 100.0]})
    sites = pd.DataFrame({"id_site": ["S01", "S02"], "ville": ["S1", "S2"], "lat": [0.0, 0.0], "lon": [0.0, 0.0],
                          "capacite_t_jour": [1000, 1000], "nb_lignes": [2, 2], "cout_fixe_dt": [cout_fixe, cout_fixe]})
    distances = {("Z01", "S01"): 10, ("Z01", "S02"): 50, ("Z02", "S01"): 60, ("Z02", "S02"): 10}
    return {"zones": zones, "sites": sites, "distances": distances}


def _params():
    p = load_params()
    p.update(cout_tkm_olives=1.0, budget_ouverture_dt=1e9)
    return p


@pytest.mark.skip(reason="module pas encore implémenté")
def test_m1_couts_fixes_faibles_les_deux_sites_ouvrent():
    res = resoudre(_donnees(1000), _params())
    assert res["statut"] == "optimal"
    assert res["objectif"] == pytest.approx(4000)
    assert set(res["sorties"]["huileries_ouvertes.csv"]["id_site"]) == {"S01", "S02"}


@pytest.mark.skip(reason="module pas encore implémenté")
def test_m1_couts_fixes_eleves_seul_s2_ouvre():
    res = resoudre(_donnees(5000), _params())
    assert res["objectif"] == pytest.approx(11000)
    assert set(res["sorties"]["huileries_ouvertes.csv"]["id_site"]) == {"S02"}
