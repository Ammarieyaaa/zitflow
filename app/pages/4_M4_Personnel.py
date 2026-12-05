"""Page M4 – Planning du personnel. Responsable : Membre 4."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import streamlit as st  # noqa: E402

from app.page_modele import entete_page  # noqa: E402

entete_page("M4 – Planning du personnel", membre=4, module='M4')

st.info("""TODO (Membre 4) :
- paramètres modifiables, bouton « résoudre ce module » (appelle modules.m4_personnel.optimizer.run)
- résultats : Effectif par huilerie et par semaine, coût salarial, alerte si postes non couverts.
- statut du module (metrics.json)""")
