"""Tests automatisés du moteur de scénarios (T1 à T15).

Responsable : Membre 5 (May)
Lancer avec : pytest orchestrator/tests/test_scenarios.py -v
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import pandas as pd
import pytest

from common.contract import MODULES
from common.io import DATA_DIR, OUTPUTS_DIR, load_params, read_data
from orchestrator.scenario_engine import (
    CHAMPS_SCENARIO_OBLIGATOIRES,
    SCENARIOS_PATH,
    ScenarioError,
    appliquer_scenario,
    calculer_comparaison,
    charger_scenarios,
    executer_scenario,
    extraire_kpis,
    lire_metrics_scenario,
)


def _snapshot_dir(dossier: Path) -> dict[str, bytes]:
    return {p.name: p.read_bytes() for p in sorted(dossier.iterdir()) if p.is_file()}


def test_t1_chargement_scenarios_json():
    """T1 : scenarios.json valide, S0..S8 présents, IDs uniques, champs obligatoires."""
    scenarios = charger_scenarios(SCENARIOS_PATH)
    ids = [sc["id"] for sc in scenarios]
    assert ids == [f"S{i}" for i in range(9)]
    assert len(set(ids)) == 9
    for sc in scenarios:
        for champ in CHAMPS_SCENARIO_OBLIGATOIRES:
            assert champ in sc


def test_t2_scenario_reference_ne_modifie_rien(tmp_path):
    """T2 : S0 ne modifie aucune donnée par rapport à data/."""
    avant_ref = _snapshot_dir(DATA_DIR)
    res = appliquer_scenario("S0", data_dir=DATA_DIR, output_dir=tmp_path / "out_s0")

    assert res["verifications"] == []
    for nom in ("zones.csv", "recolte.csv", "parametres.json", "marches.csv", "produits.csv", "lignes_conditionnement.csv"):
        assert (res["data_dir"] / nom).read_text(encoding="utf-8") == (DATA_DIR / nom).read_text(encoding="utf-8")
    assert _snapshot_dir(DATA_DIR) == avant_ref


def test_t3_s1_secheresse(tmp_path):
    """T3 : S1 multiplie prevision_olives_t (et apport_t / olives_t) par 0,7."""
    res = appliquer_scenario("S1", data_dir=DATA_DIR, output_dir=tmp_path / "out_s1")
    z_ref = read_data("zones.csv").set_index("id_zone")
    z_s1 = pd.read_csv(res["data_dir"] / "zones.csv").set_index("id_zone")
    assert (z_s1["prevision_olives_t"] / z_ref["prevision_olives_t"]).to_list() == pytest.approx([0.7] * len(z_ref))
    assert (z_s1["apport_t"] / z_ref["apport_t"]).to_list() == pytest.approx([0.7] * len(z_ref), abs=1e-4)

    r_ref = read_data("recolte.csv")
    r_s1 = pd.read_csv(res["data_dir"] / "recolte.csv")
    assert r_s1["olives_t"].sum() == pytest.approx(r_ref["olives_t"].sum() * 0.7, abs=0.05)


def test_t4_s2_recolte_record(tmp_path):
    """T4 : S2 multiplie les prévisions par 1,4 et fixe budget_ouverture_dt = 1 100 000."""
    res = appliquer_scenario("S2", data_dir=DATA_DIR, output_dir=tmp_path / "out_s2")
    z_ref = read_data("zones.csv")
    z_s2 = pd.read_csv(res["data_dir"] / "zones.csv")
    assert z_s2["prevision_olives_t"].sum() == pytest.approx(z_ref["prevision_olives_t"].sum() * 1.4)
    assert res["params"]["budget_ouverture_dt"] == 1100000


def test_t5_s3_panne_sfax(tmp_path):
    """T5 : S3 interdit S01 via sites_interdits=['S01'] et capacité S01 = 0."""
    res = appliquer_scenario("S3", data_dir=DATA_DIR, output_dir=tmp_path / "out_s3")
    assert res["params"].get("sites_interdits") == ["S01"]

    sites_ref = read_data("sites_candidats.csv").set_index("id_site")
    sites_s3 = pd.read_csv(res["data_dir"] / "sites_candidats.csv").set_index("id_site")
    assert sites_s3.at["S01", "capacite_t_jour"] == 0.0
    assert sites_s3.at["S02", "capacite_t_jour"] == sites_ref.at["S02", "capacite_t_jour"]


def test_t6_s4_carburant_plus_20(tmp_path):
    """T6 : S4 augmente de 20 % cout_tkm_olives, cout_tkm_huile et cout_km_camion."""
    p_ref = load_params()
    res = appliquer_scenario("S4", data_dir=DATA_DIR, output_dir=tmp_path / "out_s4")
    for cle in ("cout_tkm_olives", "cout_tkm_huile", "cout_km_camion"):
        assert res["params"][cle] == pytest.approx(p_ref[cle] * 1.2)


def test_t7_s5_boom_export(tmp_path):
    """T7 : S5 augmente IT, ES, FR, US, CN de 25 % sans modifier TN."""
    res = appliquer_scenario("S5", data_dir=DATA_DIR, output_dir=tmp_path / "out_s5")
    m_ref = read_data("marches.csv").set_index("id_marche")
    m_s5 = pd.read_csv(res["data_dir"] / "marches.csv").set_index("id_marche")

    for marche in ("IT", "ES", "FR", "US", "CN"):
        assert m_s5.at[marche, "demande_t_sem"] == pytest.approx(m_ref.at[marche, "demande_t_sem"] * 1.25)
    assert m_s5.at["TN", "demande_t_sem"] == pytest.approx(m_ref.at["TN", "demande_t_sem"])


def test_t8_s6_manque_main_oeuvre(tmp_path):
    """T8 : S6 fixe pool_saisonniers = 5 et interim_max = 3."""
    res = appliquer_scenario("S6", data_dir=DATA_DIR, output_dir=tmp_path / "out_s6")
    assert res["params"]["pool_saisonniers"] == 5
    assert res["params"]["interim_max"] == 3


def test_t9_s7_norme_stricte(tmp_path):
    """T9 : S7 abaisse acidite_max_pct de EV à 0,6 % dans produits.csv sans toucher V et VC."""
    res = appliquer_scenario("S7", data_dir=DATA_DIR, output_dir=tmp_path / "out_s7")
    prod_ref = read_data("produits.csv").set_index("id_produit")
    prod_s7 = pd.read_csv(res["data_dir"] / "produits.csv").set_index("id_produit")

    assert prod_s7.at["EV", "acidite_max_pct"] == pytest.approx(0.6)
    assert prod_s7.at["V", "acidite_max_pct"] == pytest.approx(prod_ref.at["V", "acidite_max_pct"])
    assert prod_s7.at["VC", "acidite_max_pct"] == pytest.approx(prod_ref.at["VC", "acidite_max_pct"])


def test_t10_s8_deuxieme_ligne(tmp_path):
    """T10 : S8 porte la capacité de LC1 à 200 t/semaine sans modifier LC2."""
    res = appliquer_scenario("S8", data_dir=DATA_DIR, output_dir=tmp_path / "out_s8")
    lig_ref = read_data("lignes_conditionnement.csv").set_index("id_ligne")
    lig_s8 = pd.read_csv(res["data_dir"] / "lignes_conditionnement.csv").set_index("id_ligne")

    assert lig_s8.at["LC1", "capacite_t_sem"] == pytest.approx(200.0)
    assert lig_s8.at["LC2", "capacite_t_sem"] == pytest.approx(lig_ref.at["LC2", "capacite_t_sem"])


def test_t11_independance_des_scenarios(tmp_path):
    """T11 : S1 ne modifie pas S2, et les données originales de data/ restent intactes."""
    avant_ref = _snapshot_dir(DATA_DIR)
    res_s1 = appliquer_scenario("S1", data_dir=DATA_DIR, output_dir=tmp_path / "out_s1")
    res_s2 = appliquer_scenario("S2", data_dir=DATA_DIR, output_dir=tmp_path / "out_s2")

    z_s1 = pd.read_csv(res_s1["data_dir"] / "zones.csv")
    z_s2 = pd.read_csv(res_s2["data_dir"] / "zones.csv")
    z_ref = read_data("zones.csv")

    assert z_s1["prevision_olives_t"].sum() == pytest.approx(z_ref["prevision_olives_t"].sum() * 0.7)
    assert z_s2["prevision_olives_t"].sum() == pytest.approx(z_ref["prevision_olives_t"].sum() * 1.4)
    assert _snapshot_dir(DATA_DIR) == avant_ref


def test_t12_repetition_sans_accumulation(tmp_path):
    """T12 : Deux applications successives de S1 repartent de la référence sans cumul."""
    out = tmp_path / "out_s1"
    z_ref = read_data("zones.csv")
    appliquer_scenario("S1", data_dir=DATA_DIR, output_dir=out)
    res2 = appliquer_scenario("S1", data_dir=DATA_DIR, output_dir=out)
    z2 = pd.read_csv(res2["data_dir"] / "zones.csv")
    assert z2["prevision_olives_t"].sum() == pytest.approx(z_ref["prevision_olives_t"].sum() * 0.7)


def test_t13_calcul_kpi_et_comparaison(tmp_path):
    """T13 : Lecture des metrics, comparaison, référence nulle -> variation None, absence gérée."""
    out_root = tmp_path / "outputs"
    for dossier, obj_m1, perte_t, recette, part_ev in [
        ("reference", 800000.0, 0.0, 2000000.0, 80.0),
        ("S1", 600000.0, 100.0, 1500000.0, 75.0),
    ]:
        for code, nom_mod in MODULES.items():
            d = out_root / dossier / nom_mod
            d.mkdir(parents=True, exist_ok=True)
            obj = obj_m1 if code == "M1" else (100000.0 if code in ("M2", "M3", "M4", "M6", "M8", "M9") else 0.0)
            ind: dict = {}
            if code == "M2":
                ind = {"olives_perdues_t": perte_t, "olives_perdues_pct": 0.0}
            elif code == "M5":
                ind = {"part_EV_pct": part_ev}
            elif code == "M7":
                ind = {"recette_dt": recette}
            elif code == "M9":
                ind = {"km": 500.0}
            (d / "metrics.json").write_text(
                json.dumps({"module": code, "statut": "optimal", "objectif": obj, "indicateurs": ind}),
                encoding="utf-8",
            )

    k_s0 = extraire_kpis("S0", outputs_dir=out_root, data_dir=DATA_DIR)
    k_s1 = extraire_kpis("S1", outputs_dir=out_root, data_dir=DATA_DIR)

    assert k_s0["valeurs"]["cout_total_dt"] == pytest.approx(1400000.0)
    assert k_s0["valeurs"]["marge_dt"] == pytest.approx(600000.0)
    assert k_s1["valeurs"]["cout_total_dt"] == pytest.approx(1200000.0)

    comp = calculer_comparaison(k_s1, k_s0).set_index("cle")
    assert comp.at["cout_total_dt", "difference"] == pytest.approx(-200000.0)
    assert comp.at["cout_total_dt", "variation_pct"] == pytest.approx(-14.29, abs=0.05)
    # Référence nulle -> différence calculée mais variation_pct à None (pas de division par zéro)
    assert comp.at["olives_perdues_t", "difference"] == pytest.approx(100.0)
    assert pd.isna(comp.at["olives_perdues_t", "variation_pct"])
    # CSV absents -> taux d'utilisation à None (jamais 0 inventé)
    assert k_s0["valeurs"]["utilisation_huileries_pct"] is None


def test_t14_robustesse_erreurs_et_resultats_incomplets(tmp_path):
    """T14 : Scénario inconnu, JSON invalide, fichier/paramètre absent, module infaisable/manquant."""
    # 1. Scénario inconnu
    with pytest.raises(ScenarioError, match="inconnu"):
        appliquer_scenario("S99", data_dir=DATA_DIR, output_dir=tmp_path / "o1")

    # 2. JSON absent ou invalide
    with pytest.raises(ScenarioError, match="introuvable"):
        charger_scenarios(tmp_path / "inexistant.json")
    bad_json = tmp_path / "bad.json"
    bad_json.write_text("{invalide", encoding="utf-8")
    with pytest.raises(ScenarioError, match="invalide"):
        charger_scenarios(bad_json)

    # 3. Fichier de données absent
    empty_data = tmp_path / "empty_data"
    empty_data.mkdir()
    with pytest.raises(ScenarioError):
        appliquer_scenario("S1", data_dir=empty_data, output_dir=tmp_path / "o2")

    # 4. Paramètre introuvable dans parametres.json
    data_sans_param = tmp_path / "data_bad_param"
    shutil.copytree(DATA_DIR, data_sans_param)
    p = json.loads((data_sans_param / "parametres.json").read_text(encoding="utf-8"))
    del p["pool_saisonniers"]
    (data_sans_param / "parametres.json").write_text(json.dumps(p), encoding="utf-8")
    with pytest.raises(ScenarioError, match="pool_saisonniers"):
        appliquer_scenario("S6", data_dir=data_sans_param, output_dir=tmp_path / "o3")

    # 5. Résultat infaisable + module manquant -> est_complet False, KPI dépendant à None
    out_inc = tmp_path / "out_inc"
    m1_dir = out_inc / "S1" / MODULES["M1"]
    m1_dir.mkdir(parents=True)
    (m1_dir / "metrics.json").write_text(
        json.dumps({"module": "M1", "statut": "infaisable", "objectif": None, "indicateurs": {}}),
        encoding="utf-8",
    )
    k = extraire_kpis("S1", outputs_dir=out_inc, data_dir=DATA_DIR)
    assert k["est_complet"] is False
    assert "M1" in k["modules_infaisables"]
    assert "M2" in k["modules_manquants"]
    assert k["valeurs"]["cout_total_dt"] is None
    assert lire_metrics_scenario("S1", outputs_dir=out_inc)["M2"] is None


def test_t15_integration_orchestrateur_s0_et_perturbations():
    """T15 : Exécution réelle de S0 et S7 via orchestrator.run_all.run_chain dans des dossiers séparés."""
    avant_ref = _snapshot_dir(DATA_DIR)
    try:
        bilan_s0 = executer_scenario("S0")
        bilan_s7 = executer_scenario("S7")

        assert bilan_s0["est_complet"] is True
        assert bilan_s7["est_complet"] is True
        assert (OUTPUTS_DIR / "reference" / "m5_melange" / "metrics.json").is_file()
        assert (OUTPUTS_DIR / "S7" / "m5_melange" / "metrics.json").is_file()

        # Sur S7 (EV max 0,6 % vs 0,8 %), M5 réel produit strictement moins d'EV que sur S0
        assert bilan_s7["kpis"]["valeurs"]["part_ev_pct"] < bilan_s0["kpis"]["valeurs"]["part_ev_pct"]
        assert _snapshot_dir(DATA_DIR) == avant_ref
    finally:
        shutil.rmtree(OUTPUTS_DIR / "S7", ignore_errors=True)
        shutil.rmtree(OUTPUTS_DIR / "_scenarios_data" / "S7", ignore_errors=True)
