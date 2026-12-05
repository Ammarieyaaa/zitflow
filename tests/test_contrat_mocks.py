"""Les mocks respectent le contrat : la chaîne peut tourner sans aucun module implémenté."""
import pandas as pd
import pytest

from common.contract import CONTRACT, MODULES, PRODUCER
from common.io import MOCKS_DIR, load_params
from tools.validate_contract import valider_module, verifier_fichier


@pytest.mark.parametrize("fichier", list(CONTRACT))
def test_mock_conforme_au_contrat(fichier):
    df = pd.read_csv(MOCKS_DIR / MODULES[PRODUCER[fichier]] / fichier)
    assert verifier_fichier(df, fichier, load_params()) == []


@pytest.mark.parametrize("code", list(MODULES))
def test_dossier_mock_complet(code):
    erreurs, _ = valider_module(code, MOCKS_DIR / MODULES[code], load_params())
    assert erreurs == []


def test_validateur_detecte_une_colonne_manquante():
    df = pd.read_csv(MOCKS_DIR / "m7_marches" / "ventes.csv").drop(columns="recette_dt")
    erreurs = verifier_fichier(df, "ventes.csv", load_params())
    assert erreurs and "recette_dt" in erreurs[0]


def test_validateur_detecte_un_identifiant_inconnu():
    df = pd.read_csv(MOCKS_DIR / "m1_localisation" / "affectation_zones.csv")
    df.loc[0, "id_zone"] = "Z99"
    assert any("Z99" in e for e in verifier_fichier(df, "affectation_zones.csv", load_params()))
