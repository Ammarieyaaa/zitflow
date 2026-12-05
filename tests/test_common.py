"""Tests de la bibliothèque partagée (common/) : distance, contrat, prix, écriture des sorties."""
import json

import pandas as pd
import pytest

from common.contract import CONTRACT, ContractError, check_columns
from common.io import distance_km, haversine_km, prix_vente, vente_autorisee, vide, write_metrics, write_output


def test_haversine_un_degre_de_latitude():
    assert haversine_km(35.0, 10.0, 36.0, 10.0) == pytest.approx(111.19, abs=0.01)


def test_distance_applique_le_facteur_de_detour():
    assert distance_km(35.0, 10.0, 36.0, 10.0) == pytest.approx(111.19 * 1.3, abs=0.02)


def test_distance_sousse_monastir_coherente_avec_l_arc_du_document():
    # arcs_routiers.csv : Sousse - Monastir = 23,4 km, calculé comme en C4
    assert distance_km(35.826, 10.636, 35.777, 10.826) == pytest.approx(23.4, abs=0.1)


def test_check_columns_signale_la_colonne_manquante():
    df = pd.DataFrame(columns=[c for c in CONTRACT["ventes.csv"] if c != "recette_dt"])
    with pytest.raises(ContractError, match="recette_dt"):
        check_columns(df, "ventes.csv")


def test_check_columns_accepte_les_colonnes_exactes():
    check_columns(vide("collecte.csv"), "collecte.csv")


def test_prix_vente_regles():
    assert prix_vente("EV", "BT", "US") == 17000
    assert prix_vente("EV", "BD", "TN") == 12500
    assert prix_vente("V", "VR", "IT") == 10000      # vrac = prix du produit
    assert not vente_autorisee("VC", "BT", "FR")     # pas de VC en bouteille
    with pytest.raises(ValueError):
        prix_vente("VC", "BT", "FR")


def test_write_output_refuse_un_fichier_hors_contrat(tmp_path):
    df = pd.DataFrame({"id_zone": ["Z01"], "semaine": [1]})
    with pytest.raises(ContractError):
        write_output(df, "collecte.csv", out_dir=tmp_path)


def test_write_metrics_format_b5(tmp_path):
    write_metrics("M2", "infaisable", None, 0.1, 10, 5, out_dir=tmp_path)
    m = json.loads((tmp_path / "metrics.json").read_text(encoding="utf-8"))
    assert list(m) == ["module", "statut", "objectif", "temps_resolution_s", "nb_variables",
                       "nb_contraintes", "indicateurs", "hypotheses"]
    assert m["statut"] == "infaisable" and m["objectif"] is None
