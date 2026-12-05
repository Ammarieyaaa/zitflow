"""Page Carte. Responsable : Membre 8."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import streamlit as st  # noqa: E402

from app.page_modele import entete_page  # noqa: E402

entete_page("Carte", membre=8, module=None)

st.info("""TODO (Membre 8) :
- folium.Map centrée sur 35,5 N ; 10,2 E
- couches : zones, huileries (vert ouvert, gris fermé), flux de collecte, ports, chemins d'export (M8), tournées (M9)
- folium.LayerControl, intégration avec streamlit-folium
- faisable dès aujourd'hui avec les mocks""")
