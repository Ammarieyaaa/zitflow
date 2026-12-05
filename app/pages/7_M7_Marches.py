"""Page M7 – Allocation aux marchés. Responsable : Membre 7."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import streamlit as st  # noqa: E402

from app.page_modele import entete_page  # noqa: E402

entete_page("M7 – Allocation aux marchés", membre=7, module='M7')

st.info("""TODO (Membre 7) :
- paramètres modifiables, bouton « résoudre ce module » (appelle modules.m7_marches.optimizer.run)
- résultats : Ventes par marché (barres), recette totale, contrats honorés (vert/rouge).
- statut du module (metrics.json)""")
