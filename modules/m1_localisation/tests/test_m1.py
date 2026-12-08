"""Test à la main de M1 (fiche de la partie E), écrit en pytest.

Retirer @pytest.mark.skip quand resoudre() est implémentée. Responsable : Membre 1.
"""
import shutil

import pandas as pd
import pytest

from common.contract import CONTRACT
from common.io import OUTPUTS_DIR, load_params, read_metrics
from modules.m1_localisation.optimizer import resoudre, run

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



def test_m1_couts_fixes_faibles_les_deux_sites_ouvrent():
    res = resoudre(_donnees(1000), _params())
    assert res["statut"] == "optimal"
    assert res["objectif"] == pytest.approx(4000)
    assert set(res["sorties"]["huileries_ouvertes.csv"]["id_site"]) == {"S01", "S02"}



def test_m1_couts_fixes_eleves_seul_s2_ouvre():
    res = resoudre(_donnees(5000), _params())
    assert res["objectif"] == pytest.approx(11000)
    assert set(res["sorties"]["huileries_ouvertes.csv"]["id_site"]) == {"S02"}


def test_m1_infaisable_budget_insuffisant():
    """Un budget insuffisant pour ouvrir un site renvoie infaisable et des sorties vides conformes au contrat."""
    params = _params()
    params["budget_ouverture_dt"] = 100.0
    res = resoudre(_donnees(5000), params)
    assert res["statut"] == "infaisable"
    assert res["objectif"] is None
    for fichier in ("huileries_ouvertes.csv", "affectation_zones.csv"):
        df = res["sorties"][fichier]
        assert df.empty
        assert list(df.columns) == CONTRACT[fichier]


def test_m1_run_infaisable_ecrit_metrics_et_sorties_vides():
    """run() écrit toujours metrics.json et les CSV vides conformes même si le problème est infaisable."""
    scenario = "_test_m1_infaisable"
    params = load_params()
    params["budget_ouverture_dt"] = 100.0
    dossier = OUTPUTS_DIR / scenario
    try:
        metrics = run(scenario=scenario, params=params)
        assert metrics["module"] == "M1"
        assert metrics["statut"] == "infaisable"
        assert metrics["objectif"] is None

        metrics_lu = read_metrics("M1", scenario=scenario)
        assert metrics_lu is not None
        assert metrics_lu["statut"] == "infaisable"
        assert metrics_lu["objectif"] is None

        for fichier in ("huileries_ouvertes.csv", "affectation_zones.csv"):
            df = pd.read_csv(dossier / "m1_localisation" / fichier, encoding="utf-8")
            assert df.empty
            assert list(df.columns) == CONTRACT[fichier]
    finally:
        shutil.rmtree(dossier, ignore_errors=True)
