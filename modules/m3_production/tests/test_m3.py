"""Tests M3. Lancer depuis la racine du depot : python -m pytest modules/m3_production -v"""
import json

import pandas as pd
import pytest

from modules.m3_production import optimizer


@pytest.fixture
def donnees(tmp_path):
    data, inp, out = tmp_path / "data", tmp_path / "in", tmp_path / "out"
    data.mkdir(), inp.mkdir()
    pd.DataFrame({
        "id_qualite": ["Q1", "Q2", "Q3"], "acidite_pct": [0.4, 1.2, 2.8],
        "part_frais": [0.55, 0.30, 0.15], "part_stocke": [0.25, 0.40, 0.35],
    }).to_csv(data / "qualites.csv", index=False)
    pd.DataFrame({
        "id_produit": ["EV", "V", "VC"], "acidite_max_pct": [0.8, 2.0, 3.3],
        "prix_dt_t": [12000, 10000, 8500],
    }).to_csv(data / "produits.csv", index=False)
    (data / "parametres.json").write_text(json.dumps({
        "rendement": 0.20, "cout_lancement_ligne_dt": 6000,
        "cout_trituration_dt_t": 45, "cout_stock_olives_dt_t": 15,
        "penalite_olive_perdue_dt_t": 2000,
    }))
    # 1 huilerie, 1 ligne de 60 t/semaine (capacite_t_jour = 60/7)
    pd.DataFrame({"id_site": ["S01"], "capacite_t_jour": [60 / 7], "nb_lignes": [1]}
                 ).to_csv(inp / "huileries_ouvertes.csv", index=False)
    pd.DataFrame({"id_zone": ["Z01", "Z01"], "id_site": ["S01", "S01"],
                  "semaine": [1, 2], "olives_t": [100.0, 0.0]}
                 ).to_csv(inp / "collecte.csv", index=False)
    return data, inp, out


def test_a_la_main(donnees):
    """Fiche M3 : R=(100,0), ligne 60 t/sem, W=1."""
    data, inp, out = donnees
    met = optimizer.run(data, inp, out, {"ignorer_personnel": True})
    df = pd.read_csv(out / "production.csv").set_index("semaine")
    assert met["statut"] == "optimal"
    assert df.loc[1, "olives_fraiches_t"] == pytest.approx(60)
    assert df.loc[1, "olives_stockees_t"] == pytest.approx(40)
    assert list(df["lignes_lancees"]) == [1, 1]
    assert df.loc[1, "huile_Q1_t"] == pytest.approx(6.6)
    assert df.loc[2, "huile_Q1_t"] == pytest.approx(2.0)
    assert df[["huile_Q1_t", "huile_Q2_t", "huile_Q3_t"]].to_numpy().sum() == pytest.approx(20)
    assert met["indicateurs"]["olives_non_traitees_t"] == pytest.approx(0)


def test_pas_de_ligne_disponible_reste_faisable(donnees):
    """Boucle 2 extreme : lignes_max = 0 -> tout est 'non traite', pas d'infaisabilite."""
    data, inp, out = donnees
    pd.DataFrame({"id_site": ["S01"] * 2, "semaine": [1, 2], "lignes_max": [0, 0]}
                 ).to_csv(inp / "personnel.csv", index=False)
    met = optimizer.run(data, inp, out)
    assert met["statut"] == "optimal"
    assert met["indicateurs"]["olives_non_traitees_t"] == pytest.approx(100)


def test_format_sortie(donnees):
    data, inp, out = donnees
    optimizer.run(data, inp, out, {"ignorer_personnel": True})
    assert list(pd.read_csv(out / "production.csv").columns) == optimizer.OUTPUT_COLUMNS
    met = json.loads((out / "metrics.json").read_text())
    for k in ["module", "statut", "objectif", "temps_resolution_s",
              "nb_variables", "nb_contraintes", "indicateurs", "hypotheses"]:
        assert k in met