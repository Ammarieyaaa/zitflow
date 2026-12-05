"""Modèle de page commun (à enrichir par le Membre 1, tâche 1).

Chaque page de app/pages/ commence par :

    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    import streamlit as st
    from app.page_modele import entete_page
    entete_page("M5 – Mélange des huiles", membre=5, module="M5")

puis ajoute ses paramètres, son bouton « résoudre ce module » et ses résultats.
"""
from __future__ import annotations

import streamlit as st

from common.io import read_metrics

SCENARIO_PAR_DEFAUT = "reference"


def scenario_courant() -> str:
    """Scénario choisi dans l'application (partagé entre les pages par st.session_state)."""
    return st.session_state.get("scenario", SCENARIO_PAR_DEFAUT)


def entete_page(titre: str, membre: int, module: str | None = None) -> None:
    """Titre, responsable et (pour une page de module) statut lu dans metrics.json."""
    st.set_page_config(page_title=f"ZitFlow – {titre}", layout="wide")
    st.title(titre)
    st.caption(f"Responsable : Membre {membre}")
    if module:
        m = read_metrics(module, scenario_courant())
        if m is None:
            st.warning(f"{module} : pas encore lancé pour le scénario « {scenario_courant()} ».")
        elif m["statut"] == "mock":
            st.warning(f"{module} : sortie FACTICE (mock) — module pas encore implémenté.")
        else:
            col1, col2, col3 = st.columns(3)
            col1.metric("Statut", m["statut"])
            col2.metric("Objectif", "-" if m["objectif"] is None else f"{m['objectif']:,.0f}".replace(",", " "))
            col3.metric("Temps (s)", m["temps_resolution_s"])
