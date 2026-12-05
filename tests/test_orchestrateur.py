"""La chaîne complète tourne en mode mock et produit des sorties valides."""
import shutil

from common.io import OUTPUTS_DIR
from orchestrator.run_all import run_chain
from tools.validate_contract import valider


def test_chaine_complete_en_mode_mock():
    try:
        etats = run_chain("test_pytest")
        assert [e["module"] for e in etats] == [f"M{i}" for i in range(1, 10)]
        assert all(e["statut"] in {"optimal", "faisable", "infaisable", "mock"} for e in etats)
        assert valider("test_pytest") == 0
    finally:
        shutil.rmtree(OUTPUTS_DIR / "test_pytest", ignore_errors=True)
