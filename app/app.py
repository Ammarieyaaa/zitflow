"""Application ZitFlow – page d'accueil.

Lancer : streamlit run app/app.py
Responsable : Membre 1 (tâche 1), bouton « Tout lancer » relié par le Membre 7.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from common.contract import MODULES  # noqa: E402
from common.io import read_metrics  # noqa: E402

SCENARIO = "reference"
TYPES = {"M1": "PLNE", "M2": "PL", "M3": "PLM", "M4": "PLNE", "M5": "PL", "M6": "PLM", "M7": "PL", "M8": "PLNE",
         "M9": "PLNE"}

st.set_page_config(page_title="ZitFlow", layout="wide")
st.title("ZitFlow – De l'oliveraie au client")
st.write(
    "Suite d'aide à la décision pour la filière huile d'olive en Tunisie : 9 modèles d'optimisation "
    "(Python + gurobipy) enchaînés, de la localisation des huileries jusqu'aux tournées de livraison."
)

st.subheader("La chaîne des modules")
st.code(
    "M1 Localisation -> M2 Collecte -> M3 Production <-> M4 Personnel -> M5 Mélange\n"
    "   -> M6 Conditionnement -> M7 Marchés -> M8 Ports\n"
    "                                       -> M9 Tournées\n"
    "Boucle 1 (pénurie)       : M7 -> M1, budget +10 %, 3 fois au maximum\n"
    "Boucle 2 (main-d'œuvre)  : M4 -> M3, moins de lignes, 3 fois au maximum",
    language=None,
)

if st.button("Tout lancer", type="primary"):
    from orchestrator.run_all import run_chain

    with st.spinner("Chaîne M1 -> M9 en cours..."):
        etats = run_chain(SCENARIO)
    nb_mock = sum(e["statut"] == "mock" for e in etats)
    st.success(f"Chaîne terminée : {9 - nb_mock} module(s) réel(s), {nb_mock} mock(s).")

st.subheader(f"État des modules (scénario « {SCENARIO} »)")
lignes = []
for code, dossier in MODULES.items():
    m = read_metrics(code, SCENARIO)
    lignes.append({
        "Module": f"{code} {dossier.split('_', 1)[1].capitalize()}",
        "Type": TYPES[code],
        "Statut": m["statut"] if m else "pas encore lancé",
        "Objectif": None if not m or m["objectif"] is None else round(m["objectif"], 2),
        "Temps (s)": m["temps_resolution_s"] if m else None,
    })
st.dataframe(pd.DataFrame(lignes), hide_index=True, width="stretch")

st.info("TODO (Membre 1) : présentation du projet, schéma des modules en image, choix du scénario "
        "(st.session_state['scenario']).")
