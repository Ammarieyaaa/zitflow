"""Tests du module M5 (Mélange des huiles) : T1 à T8.

Responsable : Membre 5 (May)
Lancer avec : pytest modules/m5_melange/tests -q
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

from common.contract import CLES_METRICS, CONTRACT, STATUTS
from common.io import DATA_DIR, MOCKS_DIR, load_params, read_data
from modules.m5_melange.optimizer import TOL, resoudre, run


@pytest.fixture
def fixture_4_sites_6_semaines() -> pd.DataFrame:
    """Production fictive 4 sites × 6 semaines répartie en 55 % Q1, 30 % Q2, 15 % Q3."""
    sites = ["S01", "S02", "S03", "S07"]
    totaux_semaine = [100.0, 120.0, 140.0, 140.0, 120.0, 100.0]
    lignes = []
    for s in sites:
        for t, tot in enumerate(totaux_semaine, start=1):
            lignes.append(
                {
                    "id_site": s,
                    "semaine": t,
                    "olives_fraiches_t": tot * 5.0,
                    "olives_stockees_t": 0.0,
                    "lignes_lancees": 2,
                    "huile_Q1_t": round(0.55 * tot, 6),
                    "huile_Q2_t": round(0.30 * tot, 6),
                    "huile_Q3_t": round(0.15 * tot, 6),
                }
            )
    return pd.DataFrame(lignes)


def _copier_data_dans(dest: Path) -> Path:
    """Copie les fichiers de référence de data/ nécessaires à M5 dans un répertoire temporaire."""
    dest.mkdir(parents=True, exist_ok=True)
    for nom in ("qualites.csv", "produits.csv", "sites_candidats.csv", "parametres.json", "utils.py"):
        shutil.copy2(DATA_DIR / nom, dest / nom)
    return dest


def test_m5_test_a_la_main():
    """T1 : Test à la main officiel (1 site usine δ=0, 1 semaine, 10 t Q1 + 15 t Q2)."""
    produits = read_data("produits.csv")
    qualites = read_data("qualites.csv")
    prix = produits.set_index("id_produit")["prix_vrac_dt_t"]

    production = pd.DataFrame(
        {
            "id_site": ["S04"],
            "semaine": [1],
            "olives_fraiches_t": [125.0],
            "olives_stockees_t": [0.0],
            "lignes_lancees": [1],
            "huile_Q1_t": [10.0],
            "huile_Q2_t": [15.0],
            "huile_Q3_t": [0.0],
        }
    )
    donnees = {
        "production": production,
        "qualites": qualites,
        "produits": produits,
        "distances_usine": {"S04": 0.0},
    }
    res = resoudre(donnees, load_params())

    assert res["statut"] == "optimal"
    finis = res["sorties"]["produits_finis.csv"].set_index("id_produit")
    assert finis.at["EV", "volume_t"] == pytest.approx(20.0, abs=TOL)
    assert finis.at["V", "volume_t"] == pytest.approx(5.0, abs=TOL)
    assert finis.at["VC", "volume_t"] == pytest.approx(0.0, abs=TOL)
    assert finis.at["EV", "acidite_pct"] == pytest.approx(0.8, abs=TOL)

    mel = res["sorties"]["melange.csv"].set_index(["id_qualite", "id_produit"])["quantite_t"]
    assert mel.at[("Q1", "EV")] == pytest.approx(10.0, abs=TOL)
    assert mel.at[("Q2", "EV")] == pytest.approx(10.0, abs=TOL)
    assert mel.at[("Q2", "V")] == pytest.approx(5.0, abs=TOL)

    objectif_attendu = 20.0 * float(prix["EV"]) + 5.0 * float(prix["V"])
    assert res["objectif"] == pytest.approx(objectif_attendu, abs=1e-4)


def test_t2_respect_acidite_max(tmp_path):
    """T2 : Pour toutes les lignes de produits_finis.csv, acidite_pct <= acidite_max_pct + TOL."""
    data_dir = _copier_data_dans(tmp_path / "data")
    in_dir = tmp_path / "inputs"
    in_dir.mkdir()
    shutil.copy2(MOCKS_DIR / "m3_production" / "production.csv", in_dir / "production.csv")
    out_dir = tmp_path / "out"

    run(data_dir, in_dir, out_dir, load_params(data_dir / "parametres.json"))

    finis = pd.read_csv(out_dir / "produits_finis.csv")
    produits = pd.read_csv(data_dir / "produits.csv").set_index("id_produit")["acidite_max_pct"]
    for row in finis.itertuples(index=False):
        assert row.acidite_pct <= float(produits[row.id_produit]) + TOL


def test_t3_conservation_huile_disponible(tmp_path):
    """T3 : Pour chaque (s, q, t), la somme des quantités mélangées ne dépasse pas H[s, q, t]."""
    data_dir = _copier_data_dans(tmp_path / "data")
    in_dir = tmp_path / "inputs"
    in_dir.mkdir()
    prod_path = MOCKS_DIR / "m3_production" / "production.csv"
    shutil.copy2(prod_path, in_dir / "production.csv")
    out_dir = tmp_path / "out"

    run(data_dir, in_dir, out_dir, load_params(data_dir / "parametres.json"))

    melange = pd.read_csv(out_dir / "melange.csv")
    prod = pd.read_csv(prod_path)
    sommes = melange.groupby(["id_site", "id_qualite", "semaine"])["quantite_t"].sum().to_dict()

    for row in prod.itertuples(index=False):
        for q in ("Q1", "Q2", "Q3"):
            h_sqt = float(getattr(row, f"huile_{q}_t"))
            utilise = float(sommes.get((row.id_site, q, int(row.semaine)), 0.0))
            assert utilise <= h_sqt + TOL


def test_t4_repartition_55_30_15_et_taille_modele(tmp_path, fixture_4_sites_6_semaines):
    """T4 : Fixture 4 sites × 6 semaines (55/30/15 %) -> VC=0, part EV ≈ 83.3 %, 216 var, 90 contr."""
    data_dir = _copier_data_dans(tmp_path / "data")
    in_dir = tmp_path / "inputs"
    in_dir.mkdir()
    fixture_4_sites_6_semaines.to_csv(in_dir / "production.csv", index=False)
    out_dir = tmp_path / "out"

    metrics = run(data_dir, in_dir, out_dir, load_params(data_dir / "parametres.json"))

    assert metrics["statut"] == "optimal"
    assert metrics["nb_variables"] == 216
    assert metrics["nb_contraintes"] == 90
    assert metrics["indicateurs"]["volume_VC_t"] == pytest.approx(0.0, abs=TOL)
    assert metrics["indicateurs"]["part_EV_pct"] == pytest.approx(83.33, abs=0.5)


def test_t5_contrat_sorties_et_metrics(tmp_path):
    """T5 : Colonnes exactes, aucune case vide, valeurs >= 0, metrics.json complet à 8 clés."""
    data_dir = _copier_data_dans(tmp_path / "data")
    in_dir = tmp_path / "inputs"
    in_dir.mkdir()
    shutil.copy2(MOCKS_DIR / "m3_production" / "production.csv", in_dir / "production.csv")
    out_dir = tmp_path / "out"

    run(data_dir, in_dir, out_dir, load_params(data_dir / "parametres.json"))

    for nom_csv in ("melange.csv", "produits_finis.csv"):
        df = pd.read_csv(out_dir / nom_csv)
        assert list(df.columns) == CONTRACT[nom_csv]
        assert not df.isna().any().any()
        for col in df.select_dtypes(include="number").columns:
            assert (df[col] >= 0).all()

    metrics = json.loads((out_dir / "metrics.json").read_text(encoding="utf-8"))
    assert list(metrics.keys()) == CLES_METRICS
    assert metrics["module"] == "M5"
    assert metrics["statut"] in STATUTS
    for cle in ("volume_EV_t", "volume_V_t", "volume_VC_t", "part_EV_pct", "valeur_brute_dt", "cout_transport_huile_dt"):
        assert cle in metrics["indicateurs"]


def test_t6_aucune_valeur_en_dur_norme_ev_06(tmp_path, fixture_4_sites_6_semaines):
    """T6 : Modifier produits.csv (EV 0.8 % -> 0.6 %) réduit strictement le volume d'EV."""
    data_ref = _copier_data_dans(tmp_path / "data_ref")
    data_s7 = _copier_data_dans(tmp_path / "data_s7")

    produits_s7 = pd.read_csv(data_s7 / "produits.csv")
    produits_s7.loc[produits_s7["id_produit"] == "EV", "acidite_max_pct"] = 0.6
    produits_s7.to_csv(data_s7 / "produits.csv", index=False)

    in_dir = tmp_path / "inputs"
    in_dir.mkdir()
    fixture_4_sites_6_semaines.to_csv(in_dir / "production.csv", index=False)

    m_ref = run(data_ref, in_dir, tmp_path / "out_ref", load_params(data_ref / "parametres.json"))
    m_s7 = run(data_s7, in_dir, tmp_path / "out_s7", load_params(data_s7 / "parametres.json"))

    assert m_s7["indicateurs"]["volume_EV_t"] < m_ref["indicateurs"]["volume_EV_t"]


@pytest.mark.parametrize("mode_defaut", ["absent", "vide_avec_entete", "vide_zero_octet", "infaisable_negatif"])
def test_t7_robustesse_entrees_invalides(tmp_path, mode_defaut):
    """T7 : Entrée absente, vide ou modèle infaisable -> pas d'exception, CSV à en-têtes, metrics.json infaisable."""
    data_dir = _copier_data_dans(tmp_path / "data")
    in_dir = tmp_path / "inputs"
    in_dir.mkdir()
    out_dir = tmp_path / "out"

    if mode_defaut == "vide_avec_entete":
        pd.DataFrame(columns=CONTRACT["production.csv"]).to_csv(in_dir / "production.csv", index=False)
    elif mode_defaut == "vide_zero_octet":
        (in_dir / "production.csv").write_text("", encoding="utf-8")
    elif mode_defaut == "infaisable_negatif":
        df_neg = pd.DataFrame(
            {
                "id_site": ["S01"],
                "semaine": [1],
                "olives_fraiches_t": [0.0],
                "olives_stockees_t": [0.0],
                "lignes_lancees": [0],
                "huile_Q1_t": [-5.0],
                "huile_Q2_t": [0.0],
                "huile_Q3_t": [0.0],
            }
        )
        df_neg.to_csv(in_dir / "production.csv", index=False)

    metrics = run(data_dir, in_dir, out_dir, load_params(data_dir / "parametres.json"))

    assert metrics["statut"] == "infaisable"
    assert metrics["objectif"] is None
    assert len(metrics["hypotheses"]) >= 1
    assert (out_dir / "metrics.json").is_file()

    for nom_csv in ("melange.csv", "produits_finis.csv"):
        df = pd.read_csv(out_dir / nom_csv)
        assert list(df.columns) == CONTRACT[nom_csv]
        assert df.empty


def test_t8_execution_autonome_module():
    """T8 : `python -m modules.m5_melange.optimizer` se termine sans erreur en < 60 s."""
    racine = Path(__file__).resolve().parents[3]
    proc = subprocess.run(
        [sys.executable, "-m", "modules.m5_melange.optimizer"],
        cwd=str(racine),
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
