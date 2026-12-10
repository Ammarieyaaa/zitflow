import pandas as pd

from common.io import load_params
from modules.m7_marches.optimizer import resoudre


def _donnees(volume_bt):
    return {
        "conditionnement": pd.DataFrame([{"id_produit": "EV", "id_format": "BT", "semaine": 1, "volume_t": volume_bt}]),
        "marches": pd.DataFrame([
            {"id_marche": "FR", "nom": "France", "demande_t_sem": 50, "contrat_min_t_sem": 0,
             "formats": "BT", "produits": "EV", "transport_dt_t": 120},
            {"id_marche": "US", "nom": "Etats-Unis", "demande_t_sem": 60, "contrat_min_t_sem": 30,
             "formats": "BT", "produits": "EV", "transport_dt_t": 260}]),
        "prix_marches": pd.DataFrame([
            {"id_marche": "FR", "id_format": "BT", "prix_dt_t": 16500},
            {"id_marche": "US", "id_format": "BT", "prix_dt_t": 17000}]),
        "produits": pd.DataFrame([{"id_produit": "EV", "nom": "Extra vierge",
                                   "acidite_max_pct": 0.8, "prix_vrac_dt_t": 12000}]),
    }


def test_a_la_main_priorite_marge():
    """Fiche M7 : 100 t d'EV en bouteilles -> 60 t aux USA, 40 t en France, aucun manque."""
    res = resoudre(_donnees(100), load_params())
    ventes = res["sorties"]["ventes.csv"].set_index("id_marche")["volume_t"]
    assert res["statut"] == "optimal"
    assert abs(ventes["US"] - 60) < 1e-6 and abs(ventes["FR"] - 40) < 1e-6
    assert res["sorties"]["manques.csv"]["manque_t"].sum() == 0
    assert abs(res["indicateurs"]["marge_dt"] - (60 * 16740 + 40 * 16380)) < 1e-3


def test_manque_si_pas_assez_de_bouteilles():
    """10 t seulement : le contrat USA (30 t) n'est pas couvert -> manque de 20 t."""
    res = resoudre(_donnees(10), load_params())
    manque = res["sorties"]["manques.csv"].set_index("id_marche")["manque_t"]
    assert abs(manque["US"] - 20) < 1e-6