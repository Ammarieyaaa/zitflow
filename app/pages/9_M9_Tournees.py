"""Page M9 – Tournées de livraison. Responsable : Membre 9."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import streamlit as st  # noqa: E402

from app.page_modele import entete_page  # noqa: E402

entete_page("M9 – Tournées de livraison", membre=9, module='M9')

st.info("""TODO (Membre 9) :
- paramètres modifiables, bouton « résoudre ce module » (appelle modules.m9_tournees.optimizer.run)
- résultats : Carte des tournées (une couleur par camion), tableau des arrivées avec la fenêtre de chaque client.
- statut du module (metrics.json)""")
