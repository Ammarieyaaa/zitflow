"""Page M1 – Localisation des huileries. Responsable : Membre 1."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import streamlit as st  # noqa: E402

from app.page_modele import entete_page  # noqa: E402

entete_page("M1 – Localisation des huileries", membre=1, module='M1')

st.info("""TODO (Membre 1) :
- paramètres modifiables, bouton « résoudre ce module » (appelle modules.m1_localisation.optimizer.run)
- résultats : Curseur « budget », carte des sites (vert = ouvert, gris = fermé), lignes zone → huilerie, tableau des coûts.
- statut du module (metrics.json)""")
