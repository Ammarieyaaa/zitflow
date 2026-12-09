import shutil

import pytest

from common.io import OUTPUTS_DIR
from orchestrator import run_all


def _faux_module(statuts=None, budgets=None, appels=None):
    statuts = statuts or {}

    def faux(code, scenario, params):
        if budgets is not None and code == "M1":
            budgets.append(params["budget_ouverture_dt"])
        if appels is not None:
            appels.append(code)
        return {"module": code, "statut": statuts.get(code, "optimal"), "temps_s": 0.0,
                "objectif": 0.0, "remarque": ""}
    return faux


def test_boucle1_augmente_le_budget_de_10_pct(monkeypatch):
    budgets, manques = [], iter([5.0, 0.0])
    monkeypatch.setattr(run_all, "run_module", _faux_module(budgets=budgets))
    monkeypatch.setattr(run_all, "manque_total", lambda s: next(manques))
    monkeypatch.setattr(run_all, "postes_non_couverts", lambda s: 0.0)
    try:
        run_all.run_chain("test_boucles", params={"budget_ouverture_dt": 1000.0})
    finally:
        shutil.rmtree(OUTPUTS_DIR / "test_boucles", ignore_errors=True)
    assert budgets == [pytest.approx(1000.0), pytest.approx(1100.0)]


def test_boucle2_relance_m3_et_m4_trois_fois_au_plus(monkeypatch):
    appels = []
    monkeypatch.setattr(run_all, "run_module", _faux_module(appels=appels))
    monkeypatch.setattr(run_all, "manque_total", lambda s: 0.0)
    monkeypatch.setattr(run_all, "postes_non_couverts", lambda s: 10.0)  # jamais résolu
    try:
        run_all.run_chain("test_boucles", params={"budget_ouverture_dt": 1.0})
    finally:
        shutil.rmtree(OUTPUTS_DIR / "test_boucles", ignore_errors=True)
    assert appels.count("M3") == 3 and appels.count("M4") == 3


def test_module_infaisable_arrete_la_chaine(monkeypatch):
    monkeypatch.setattr(run_all, "run_module", _faux_module(statuts={"M3": "infaisable"}))
    try:
        etats = run_all.run_chain("test_boucles", params={"budget_ouverture_dt": 1.0})
    finally:
        shutil.rmtree(OUTPUTS_DIR / "test_boucles", ignore_errors=True)
    assert [e["statut"] for e in etats[3:]] == ["non lancé"] * 6