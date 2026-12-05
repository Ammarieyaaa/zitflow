"""Page M2 – Collecte des olives. Responsable : Membre 2."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import streamlit as st  # noqa: E402

from app.page_modele import entete_page  # noqa: E402

entete_page("M2 – Collecte des olives", membre=2, module='M2')

st.info("""TODO (Membre 2) :
- paramètres modifiables, bouton « résoudre ce module » (appelle modules.m2_collecte.optimizer.run)
- résultats : Graphique des tonnes reçues par huilerie et par semaine (barres empilées), flux sur la carte, tableau des pertes.
- statut du module (metrics.json)""")
