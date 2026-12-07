"""Tests M3 (fiche de la partie E). Lancer : python -m pytest modules/m3_production -v"""
import pandas as pd
import pytest

from common.contract import CONTRACT
from common.io import load_params, read_data
from modules.m3_production.optimizer import resoudre


def _donnees_test_a_la_main(lignes_max=None):
    # 1 huilerie, 1 ligne de 60 t/semaine (capacite_t_jour = 60/7)
    huileries = pd.DataFrame({
        "id_site": ["S01"], "ville": ["A"], "lat": [0.0], "lon": [0.0],
        "capacite_t_jour": [60.0 / 7.0], "nb_lignes": [1], "cout_fixe_dt": [0.0],
    })
    collecte = pd.DataFrame({
        "id_zone": ["Z01", "Z01"], "id_site": ["S01", "S01"],
        "semaine": [1, 2], "olives_t": [100.0, 0.0],
    })
    return {
        "collecte": collecte,
        "huileries": huileries,
        "qualites": read_data("qualites.csv"),
        "produits": read_data("produits.csv"),
        "lignes_max": lignes_max,
        "semaines": [1, 2],
    }


def test_m3_test_a_la_main():
    """Fiche M3 : R=(100,0), ligne 60 t/sem, W=1."""
    res = resoudre(_donnees_test_a_la_main(), load_params())
    assert res["statut"] == "optimal"
    df = res["sorties"]["production.csv"].set_index("semaine")
    assert df.loc[1, "olives_fraiches_t"] == pytest.approx(60)
    assert df.loc[1, "olives_stockees_t"] == pytest.approx(40)
    assert list(df["lignes_lancees"]) == [1, 1]
    assert df.loc[1, "huile_Q1_t"] == pytest.approx(6.6)
    assert df.loc[2, "huile_Q1_t"] == pytest.approx(2.0)
    assert df[["huile_Q1_t", "huile_Q2_t", "huile_Q3_t"]].to_numpy().sum() == pytest.approx(20)
    assert res["indicateurs"]["olives_non_traitees_t"] == pytest.approx(0)


def test_m3_pas_de_ligne_disponible_reste_faisable():
    """Boucle 2 extrême : lignes_max = 0 -> tout est non traité, pas d'infaisabilité."""
    res = resoudre(_donnees_test_a_la_main(lignes_max={("S01", 1): 0, ("S01", 2): 0}), load_params())
    assert res["statut"] == "optimal"
    assert res["indicateurs"]["olives_non_traitees_t"] == pytest.approx(100)


def test_m3_format_sortie():
    res = resoudre(_donnees_test_a_la_main(), load_params())
    assert list(res["sorties"]["production.csv"].columns) == CONTRACT["production.csv"]
    for cle in ("statut", "objectif", "nb_variables", "nb_contraintes", "indicateurs", "sorties"):
        assert cle in res
