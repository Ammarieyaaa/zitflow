"""Page M6 – Conditionnement. Responsable : Membre 6."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import streamlit as st  # noqa: E402

from app.page_modele import entete_page  # noqa: E402

entete_page("M6 – Conditionnement", membre=6, module='M6')

st.info("""TODO (Membre 6) :
- paramètres modifiables, bouton « résoudre ce module » (appelle modules.m6_conditionnement.optimizer.run)
- résultats : Planning des lignes (tableau semaine × ligne), volumes par format, objectif manqué.
- statut du module (metrics.json)""")
