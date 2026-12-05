"""Page Scénarios. Responsable : Membre 5."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import streamlit as st  # noqa: E402

from app.page_modele import entete_page  # noqa: E402

entete_page("Scénarios", membre=5, module=None)

st.info("""TODO (Membre 5) :
- orchestrator/scenarios.json avec les 8 scénarios de la partie H
- appliquer_scenario() puis run_chain(scenario)
- choix d'un ou plusieurs scénarios, tableau comparatif des KPI, graphique « référence contre scénario »""")
