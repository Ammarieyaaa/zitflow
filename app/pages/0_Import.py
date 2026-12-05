"""Page Import des données. Responsable : Membre 1."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import streamlit as st  # noqa: E402

from app.page_modele import entete_page  # noqa: E402

entete_page("Import des données", membre=1, module=None)

st.info("""TODO (Membre 1) :
- st.file_uploader pour chaque fichier de C3 (CSV, Excel ou JSON)
- vérifier les colonnes avec common.contract.check_columns et les identifiants (tools/validate_contract.py)
- message d'erreur clair si une colonne manque ou si un identifiant est inconnu
- garder les données dans st.session_state""")
