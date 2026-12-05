"""Tests des données de référence (partie C3) : valeurs et contrôles de make_data.py."""
import pandas as pd
import pytest

from common.contract import DONNEES
from common.io import load_params, read_data


@pytest.mark.parametrize("fichier", list(DONNEES))
def test_colonnes_exactes_et_aucune_case_vide(fichier):
    df = read_data(fichier)
    assert list(df.columns) == DONNEES[fichier]
    assert not df.isna().any().any()


def test_total_des_apports_15626_t():
    assert read_data("zones.csv")["apport_t"].sum() == pytest.approx(15626)
    assert read_data("recolte.csv")["olives_t"].sum() == pytest.approx(15626, abs=0.01)


def test_parts_clients_100_pct():
    assert read_data("clients.csv")["part_demande"].sum() == pytest.approx(1.0)


def test_20_arcs_et_15_noeuds():
    assert len(read_data("arcs_routiers.csv")) == 20
    assert len(read_data("noeuds.csv")) == 15


def test_chemins_du_test_m8():
    arcs = read_data("arcs_routiers.csv")
    km = {frozenset((r.de, r.vers)): r.distance_km for r in arcs.itertuples()}
    # Sousse(N01) - Msaken(N15) - El Jem(N04) - Sfax(N05) = 160,5 km
    assert km[frozenset(("N01", "N15"))] + km[frozenset(("N15", "N04"))] + km[frozenset(("N04", "N05"))] \
        == pytest.approx(160.5)
    # Sousse(N01) - Enfidha(N07) - Hammamet(N08) - Radès(N12) = 167,2 km
    assert km[frozenset(("N01", "N07"))] + km[frozenset(("N07", "N08"))] + km[frozenset(("N08", "N12"))] \
        == pytest.approx(167.2)


def test_parametres_complets():
    p = load_params()
    for cle in ["jours_saison", "jours_semaine", "profil_recolte", "penalite_format_manque_dt_t",
                "cout_km_camion", "big_m", "gurobi_time_limit", "gurobi_mip_gap", "budget_ouverture_dt"]:
        assert cle in p
    assert sum(p["profil_recolte"]) == pytest.approx(1.0)


def test_fenetres_en_minutes_depuis_6h():
    c = read_data("clients.csv").set_index("id_client")
    assert (c.at["C01", "debut_min"], c.at["C01", "fin_min"]) == (120, 480)  # 8h00 - 14h00
    assert isinstance(c, pd.DataFrame)
