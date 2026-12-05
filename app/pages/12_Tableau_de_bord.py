"""Page Tableau de bord. Responsable : Membre 4."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import streamlit as st  # noqa: E402

from app.page_modele import entete_page  # noqa: E402

entete_page("Tableau de bord", membre=4, module=None)

st.info("""TODO (Membre 4) :
- lire tous les metrics.json et les sorties d'un scénario
- KPI : coût total (M1+M2+M3+M4+M6+M8+M9), recette (M7), marge, olives perdues, utilisation des huileries, part d'EV, contrats honorés, km
- st.metric + graphiques Plotly
- bouton « Exporter en Excel » (un onglet par fichier de sortie)""")
