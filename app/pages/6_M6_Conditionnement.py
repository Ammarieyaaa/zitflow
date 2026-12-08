"""Page M6 – Conditionnement. Responsable : Membre 6."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import plotly.express as px  # noqa: E402
import streamlit as st  # noqa: E402

from app.page_modele import (PALETTE_GRAPHIQUES, a_savoir, afficher_tableau, bouton_resoudre,  # noqa: E402
                             entete_page, kpis_indicateurs, lire_parametres_session, lire_sortie,
                             panneau, pied_page, section, vide)
from modules.m6_conditionnement.optimizer import run  # noqa: E402

# Doit être appelé en premier : titre, statut, objectif, temps (lus dans metrics.json)
metrics = entete_page("M6 – Conditionnement", membre=6, module="M6")

# ---- 1. Paramètres modifiables ----
section("Paramètres", "Modifiez un paramètre puis relancez le module.")
base = dict(lire_parametres_session())      # dictionnaire COMPLET : run() ne recharge pas le fichier
with panneau(cle="m6"):
    c1, c2 = st.columns(2)
    with c1:
        cout_chg = st.number_input("Coût d'un changement de format (DT)", min_value=0.0,
                                   value=float(base["cout_changement_format_dt"]), step=100.0)
    with c2:
        penalite = st.number_input("Pénalité par tonne d'objectif manqué (DT/t)", min_value=0.0,
                                   value=float(base["penalite_format_manque_dt_t"]), step=100.0)
    params = {**base, "cout_changement_format_dt": cout_chg, "penalite_format_manque_dt_t": penalite}
    bouton_resoudre(run, params, cle="m6")   # lance run(), puis recharge la page

# ---- 2. Résultats ----
cond = lire_sortie("m6_conditionnement", "conditionnement.csv")
lignes = lire_sortie("m6_conditionnement", "lignes_format.csv")
if cond is None or lignes is None:
    section("Résultats")
    vide()
    pied_page()
    st.stop()

section("Indicateurs")
kpis_indicateurs(metrics, {"bouteilles_manquantes_t": "Bouteilles manquantes (t)",
                           "manque_total_t": "Objectif manqué, tous formats (t)",
                           "nb_changements_format": "Réglages de lignes (nombre)"})

section("Planning des lignes", "Format sur lequel chaque ligne est réglée, semaine par semaine.")
planning = lignes.pivot(index="semaine", columns="id_ligne", values="id_format").fillna("—").reset_index()
afficher_tableau(planning, hauteur=260)

section("Volumes par format et par semaine", "Barres empilées : une couleur par format.")
vol = cond.groupby(["semaine", "id_format"], as_index=False)["volume_t"].sum()
fig = px.bar(vol, x="semaine", y="volume_t", color="id_format", barmode="stack",
             color_discrete_sequence=PALETTE_GRAPHIQUES,
             labels={"semaine": "Semaine", "volume_t": "Volume conditionné (t)", "id_format": "Format"})
fig.update_xaxes(dtick=1)
st.plotly_chart(fig, use_container_width=True)

manque = (metrics or {}).get("indicateurs", {}).get("manque_total_t", 0)
if manque and manque > 0:
    a_savoir(f"{manque:.0f} t d'objectif ne sont pas atteintes : les lignes réglées n'ont pas assez de capacité "
             "pour la demande (goulot d'étranglement).")
else:
    a_savoir("Tous les objectifs de bouteilles et de bidons sont atteints.")

pied_page()
