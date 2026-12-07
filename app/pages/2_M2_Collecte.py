
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import plotly.express as px  # noqa: E402
import streamlit as st

from app.page_modele import (PALETTE_GRAPHIQUES, a_savoir, afficher_tableau, bouton_resoudre,  # noqa: E402
                             entete_page, kpis_indicateurs, lire_parametres_session, lire_sortie,
                             panneau, pied_page, section, vide)
from modules.m2_collecte.optimizer import run  # noqa: E402

# Doit être appelé en premier : titre, statut, objectif, temps (lus dans metrics.json)
metrics = entete_page("M2 – Collecte des olives", membre=2, module="M2")

# ---- 1. Paramètres modifiables ----
section("Paramètres", "Modifiez un paramètre puis relancez le module.")
base = dict(lire_parametres_session())      # dictionnaire COMPLET : run() ne recharge pas le fichier
with panneau(cle="m2"):
    c1, c2, c3 = st.columns(3)
    with c1:
        penalite = st.number_input("Pénalité par tonne perdue (DT/t)", min_value=0.0,
                                   value=float(base["penalite_olive_perdue_dt_t"]), step=100.0)
    with c2:
        cout_tkm = st.number_input("Coût de transport (DT/t·km)", min_value=0.0,
                                   value=float(base["cout_tkm_olives"]), step=0.01, format="%.3f")
    with c3:
        dmax = st.number_input("Distance maximale (km)", min_value=0.0,
                               value=float(base["distance_max_km"]), step=10.0)
    params = {**base, "penalite_olive_perdue_dt_t": penalite,
              "cout_tkm_olives": cout_tkm, "distance_max_km": dmax}
    bouton_resoudre(run, params, cle="m2")   # lance run(), puis recharge la page

# ---- 2. Résultats ----
collecte = lire_sortie("m2_collecte", "collecte.csv")
pertes = lire_sortie("m2_collecte", "olives_perdues.csv")
if collecte is None or pertes is None:
    section("Résultats")
    vide()
    pied_page()
    st.stop()

section("Indicateurs")
kpis_indicateurs(metrics, {"olives_perdues_t": "Olives perdues (t)",
                           "olives_perdues_pct": "Part de la récolte perdue (%)",
                           "cout_transport_dt": "Coût de transport (DT)",
                           "cout_penalites_dt": "Coût des pénalités (DT)"})

section("Tonnes reçues par huilerie et par semaine", "Barres empilées : une couleur par huilerie.")
recu = collecte.groupby(["semaine", "id_site"], as_index=False)["olives_t"].sum()
fig = px.bar(recu, x="semaine", y="olives_t", color="id_site", barmode="stack",
color_discrete_sequence=PALETTE_GRAPHIQUES,
labels={"semaine": "Semaine", "olives_t": "Olives reçues (t)", "id_site": "Huilerie"})
fig.update_xaxes(dtick=1)
st.plotly_chart(fig, use_container_width=True)

section("Olives perdues", "Seules les lignes non nulles sont affichées.")
perdues = pertes[pertes["olives_perdues_t"] > 0]
if perdues.empty:
    a_savoir("Aucune olive perdue : les huileries ouvertes absorbent toute la récolte chaque semaine.")
else:
    afficher_tableau(perdues, formats={"olives_perdues_t": "%.1f"}, hauteur=250)
    semaines = sorted(perdues["semaine"].unique())
    a_savoir("Les pertes apparaissent aux semaines " + ", ".join(str(int(s)) for s in semaines)
+ " : la récolte y dépasse la capacité hebdomadaire des huileries ouvertes (capacité par jour × 7).")

pied_page()