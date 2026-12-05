"""Page M3 – Planification de la production. Responsable : Membre 3."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import streamlit as st  # noqa: E402

from app.page_modele import entete_page  # noqa: E402

entete_page("M3 – Planification de la production", membre=3, module='M3')

st.info("""TODO (Membre 3) :
- paramètres modifiables, bouton « résoudre ce module » (appelle modules.m3_production.optimizer.run)
- résultats : Lignes lancées par huilerie et par semaine (carte de chaleur), huile produite par qualité (barres empilées).
- statut du module (metrics.json)""")
