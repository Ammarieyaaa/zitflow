"""Test à la main de M8 (fiche de la partie E), écrit en pytest.

Retirer @pytest.mark.skip quand resoudre() est implémentée. Responsable : Membre 8.
"""
import pandas as pd  # noqa: F401
import pytest

from common.io import load_params, read_data  # noqa: F401
from modules.m8_ports.optimizer import resoudre

@pytest.mark.skip(reason="module pas encore implémenté")
def test_m8_test_a_la_main():
    ventes = pd.DataFrame({"id_produit": ["EV"], "id_format": ["VR"], "id_marche": ["IT"], "semaine": [1],
                           "volume_t": [1.0], "recette_dt": [12000.0]})
    ports = read_data("ports.csv")
    ports["capacite_t_sem"] = 1e6  # sans limite de capacité
    donnees = {"ventes": ventes, "noeuds": read_data("noeuds.csv"), "arcs": read_data("arcs_routiers.csv"),
               "ports": ports, "fret": read_data("fret.csv")}
    res = resoudre(donnees, load_params())
    route = res["sorties"]["routes_export.csv"].iloc[0]
    assert route["id_port"] == "P2"
    assert route["cout_dt"] == pytest.approx(105.00)
