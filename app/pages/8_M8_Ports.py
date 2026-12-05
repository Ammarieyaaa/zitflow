"""Page M8 – Ports et chemins d'export. Responsable : Membre 8."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import streamlit as st  # noqa: E402

from app.page_modele import entete_page  # noqa: E402

entete_page("M8 – Ports et chemins d'export", membre=8, module='M8')

st.info("""TODO (Membre 8) :
- paramètres modifiables, bouton « résoudre ce module » (appelle modules.m8_ports.optimizer.run)
- résultats : Carte : chemin vers chaque port, épaisseur selon le volume ; tableau coût par marché.
- statut du module (metrics.json)""")
