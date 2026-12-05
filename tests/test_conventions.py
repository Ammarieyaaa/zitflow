"""Les mocks respectent les conventions du groupe (common/contract.py, CONVENTIONS) pour M3, M4 et M9."""
import math

import pandas as pd
import pytest

from common.io import MOCKS_DIR, load_params, read_data

P = load_params()


def _mock(dossier, fichier):
    return pd.read_csv(MOCKS_DIR / dossier / fichier)


def test_m3_olives_stockees_sont_les_olives_mises_en_stock():
    """Reçu = trituré frais + mis en stock ; l'huile vient des fraîches (t) et du stock de t-1 ; stock final nul."""
    prod = _mock("m3_production", "production.csv").set_index(["id_site", "semaine"]).sort_index()
    recu = _mock("m2_collecte", "collecte.csv").groupby(["id_site", "semaine"])["olives_t"].sum()
    q = read_data("qualites.csv").set_index("id_qualite")
    derniere = len(P["profil_recolte"])  # dernière semaine de l'horizon
    for (site, t), ligne in prod.iterrows():
        assert ligne["olives_fraiches_t"] + ligne["olives_stockees_t"] == pytest.approx(recu[(site, t)], abs=0.01)
        stock_prec = prod.loc[(site, t - 1), "olives_stockees_t"] if t > 1 else 0.0
        for qual in ("Q1", "Q2", "Q3"):
            attendu = P["rendement"] * (q.at[qual, "part_fraiches"] * ligne["olives_fraiches_t"]
                                        + q.at[qual, "part_stockees"] * stock_prec)
            assert ligne[f"huile_{qual}_t"] == pytest.approx(attendu, abs=0.01)
        if t == derniere:
            assert ligne["olives_stockees_t"] == 0


def test_m4_lignes_max_suit_la_regle_du_groupe():
    pers = _mock("m4_personnel", "personnel.csv")
    nb_lignes = read_data("sites_candidats.csv").set_index("id_site")["nb_lignes"]
    for r in pers.itertuples():
        if r.postes_non_couverts == 0:
            assert r.lignes_max == nb_lignes[r.id_site]
        else:
            attendu = math.floor((r.permanents + r.saisonniers + r.interimaires) / P["postes_par_ligne_jour"])
            assert r.lignes_max == attendu


def test_m9_charge_t_est_la_quantite_livree():
    tournees = _mock("m9_tournees", "tournees.csv")
    ventes = _mock("m7_marches", "ventes.csv")
    parts = read_data("clients.csv").set_index("id_client")["part_demande"]
    for (semaine, camion), t in tournees.groupby(["semaine", "id_camion"]):
        t = t.sort_values("ordre")
        dernier = t.iloc[-1]
        assert dernier["vers"] == P["usine"] and dernier["charge_t"] == 0
        assert t["charge_t"].sum() <= P["cap_camion_t"] + 1e-6
    for semaine, t in tournees.groupby("semaine"):
        demande = ventes.query("id_marche == 'TN' and semaine == @semaine")["volume_t"].sum()
        for r in t[t["vers"] != P["usine"]].itertuples():
            assert r.charge_t == pytest.approx(demande * parts[r.vers], abs=0.01)
