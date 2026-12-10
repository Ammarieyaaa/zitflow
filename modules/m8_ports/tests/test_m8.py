"""Test à la main de M8 (fiche de la partie E), écrit en pytest.

Responsable : Membre 8.
"""
import pandas as pd
import pytest

from common.io import load_params, read_data
from modules.m8_ports.optimizer import resoudre


def _donnees(volume_t=1.0, marche="IT", capacite=None):
    """Petites données : un seul marché, une seule semaine. capacite = dict {port: t/sem} ou None (illimitée)."""
    ventes = pd.DataFrame({"id_produit": ["EV"], "id_format": ["VR"], "id_marche": [marche], "semaine": [1],
                           "volume_t": [volume_t], "recette_dt": [12000.0]})
    ports = read_data("ports.csv")
    ports["capacite_t_sem"] = 1e6  # sans limite de capacité
    for p, cap in (capacite or {}).items():
        ports.loc[ports["id_port"] == p, "capacite_t_sem"] = cap
    return {"ventes": ventes, "noeuds": read_data("noeuds.csv"), "arcs": read_data("arcs_routiers.csv"),
            "ports": ports, "fret": read_data("fret.csv")}


def test_m8_test_a_la_main():
    """Fiche : Sfax 119,08 ; Sousse 105,00 ; Radès 105,08 DT/t vers l'Italie -> Sousse (de très peu)."""
    res = resoudre(_donnees(), load_params())
    route = res["sorties"]["routes_export.csv"].iloc[0]
    assert route["id_port"] == "P2"
    assert route["cout_dt"] == pytest.approx(105.00)
    assert route["distance_km"] == 0.0           # port de l'usine : aucun arc utilisé
    assert route["chemin"] == "Sousse"


def test_m8_capacite_pousse_vers_rades():
    """Si Sousse est plein, le 2e meilleur port est Radès (105,08), par Sousse>Enfidha>Hammamet>Radès (167,2 km)."""
    res = resoudre(_donnees(volume_t=10.0, capacite={"P2": 5}), load_params())
    route = res["sorties"]["routes_export.csv"].iloc[0]
    assert route["id_port"] == "P3"
    assert route["distance_km"] == pytest.approx(167.2)
    assert route["chemin"] == "Sousse>Enfidha>Hammamet>Radès"
    assert route["cout_dt"] == pytest.approx(10 * 105.08)


def test_m8_chemin_vers_sfax():
    """Si Sousse et Radès sont pleins, reste Sfax : Sousse>Msaken>El Jem>Sfax (160,5 km)."""
    res = resoudre(_donnees(volume_t=10.0, capacite={"P2": 5, "P3": 5}), load_params())
    route = res["sorties"]["routes_export.csv"].iloc[0]
    assert route["id_port"] == "P1"
    assert route["distance_km"] == pytest.approx(160.5)
    assert route["chemin"] == "Sousse>Msaken>El Jem>Sfax"
    assert route["cout_dt"] == pytest.approx(10 * 119.075)


def test_m8_infaisable_si_capacites_trop_petites():
    """Pas de variable d'écart : volume > capacité de tous les ports -> infaisable, sortie vide avec les bonnes colonnes."""
    res = resoudre(_donnees(volume_t=100.0, capacite={"P1": 5, "P2": 5, "P3": 5}), load_params())
    assert res["statut"] == "infaisable"
    assert res["objectif"] is None
    assert res["sorties"]["routes_export.csv"].empty