"""Page M5 – Mélange des huiles. Responsable : Membre 5."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import streamlit as st  # noqa: E402

from app.page_modele import entete_page  # noqa: E402

entete_page("M5 – Mélange des huiles", membre=5, module='M5')

st.info("""TODO (Membre 5) :
- paramètres modifiables, bouton « résoudre ce module » (appelle modules.m5_melange.optimizer.run)
- résultats : Composition de chaque produit (camembert ou barres), acidité obtenue comparée à la norme, valeur totale.
- statut du module (metrics.json)""")
