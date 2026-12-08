"""Page M3 – Planification de la production (PLM). Responsable : Membre 3."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import plotly.express as px  # noqa: E402
import streamlit as st  # noqa: E402

from app.page_modele import (PALETTE_GRAPHIQUES, a_savoir, afficher_tableau, bouton_resoudre,  # noqa: E402
                             encart, entete_page, fmt_nombre, kpis_indicateurs,
                             lire_parametres_session, lire_sortie, panneau, pied_page, section,
                             telecharger_csv, vide)
from modules.m3_production.optimizer import run  # noqa: E402

NOMS_QUALITE = {"Q1": "Q1 (0,4 %)", "Q2": "Q2 (1,2 %)", "Q3": "Q3 (2,8 %)"}

metrics = entete_page("M3 – Planification de la production", membre=3, module="M3")

# ---- 1. Paramètres modifiables ----
section("Paramètres", "Modifiez les coûts ou le rendement puis relancez le module.")
base = dict(lire_parametres_session())
with panneau(cle="m3"):
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        cout_ligne = st.number_input("Lancement de ligne (DT/sem)", min_value=0.0,
                                     value=float(base["cout_lancement_ligne_dt"]), step=500.0)
    with c2:
        cout_trit = st.number_input("Trituration (DT/t)", min_value=0.0,
                                    value=float(base["cout_trituration_dt_t"]), step=5.0)
    with c3:
        cout_stock = st.number_input("Stockage d'olives (DT/t·sem)", min_value=0.0,
                                     value=float(base["cout_stock_olives_dt_t"]), step=1.0)
    with c4:
        rendement = st.number_input("Rendement (t huile / t olives)", min_value=0.01, max_value=1.0,
                                    value=float(base["rendement"]), step=0.01, format="%.2f")
    params = {
        **base,
        "cout_lancement_ligne_dt": cout_ligne,
        "cout_trituration_dt_t": cout_trit,
        "cout_stock_olives_dt_t": cout_stock,
        "rendement": rendement,
    }
    bouton_resoudre(run, params, cle="m3")

# ---- 2. Résultats ----
prod = lire_sortie("m3_production", "production.csv")
if prod is None or prod.empty:
    section("Résultats")
    vide()
    pied_page()
    st.stop()

ouv = lire_sortie("m1_localisation", "huileries_ouvertes.csv")
etiquette = {s: s for s in prod["id_site"].unique()}
if ouv is not None and not ouv.empty:
    etiquette.update({r.id_site: f"{r.id_site} {r.ville}" for r in ouv.itertuples()})
prod["huilerie"] = prod["id_site"].map(etiquette)

section("Indicateurs")
kpis_indicateurs(metrics, {
    "huile_totale_t": "Huile produite (t)",
    "huile_Q1_t": "Huile Q1 extra vierge (t)",
    "lignes_lancees_total": "Lignes lancées (total)",
    "olives_stockees_total_t": "Olives mises en stock (t)",
    "olives_non_traitees_t": "Olives non traitées (t)",
    "cout_production_dt": "Coût de production (DT)",
    "valeur_huile_dt": "Valeur brute de l'huile (DT)",
})

ind = (metrics or {}).get("indicateurs") or {}
non_traitees = float(ind.get("olives_non_traitees_t", 0.0))
if non_traitees > 0.05:
    encart(f"{fmt_nombre(non_traitees)} t d'olives n'ont pas pu être traitées "
           "(lignes ou capacité insuffisantes : vérifiez lignes_max de M4).", "attention")

# ---- 3. Graphiques ----
g1, g2 = st.columns(2)
with g1:
    section("Lignes lancées", "Carte de chaleur par huilerie et par semaine.")
    pivot = prod.pivot(index="huilerie", columns="semaine", values="lignes_lancees")
    fig = px.imshow(pivot, text_auto=True, aspect="auto", color_continuous_scale="YlGn",
                    labels={"x": "Semaine", "y": "", "color": "Lignes"})
    fig.update_xaxes(type="category")
    st.plotly_chart(fig, width="stretch")

with g2:
    section("Huile produite par qualité", "Barres empilées : Q1, Q2 et Q3.")
    choix = st.selectbox("Huilerie", ["Toutes"] + sorted(prod["huilerie"].unique()), key="m3_huilerie")
    d = prod if choix == "Toutes" else prod[prod["huilerie"] == choix]
    huile_q = (
        d.groupby("semaine")[["huile_Q1_t", "huile_Q2_t", "huile_Q3_t"]].sum()
        .rename(columns=lambda c: NOMS_QUALITE[c.split("_")[1]]).reset_index()
        .melt(id_vars="semaine", var_name="Qualité", value_name="Huile (t)")
    )
    fig = px.bar(huile_q, x="semaine", y="Huile (t)", color="Qualité", barmode="stack",
                 color_discrete_sequence=PALETTE_GRAPHIQUES)
    fig.update_xaxes(type="category", title="Semaine")
    st.plotly_chart(fig, width="stretch")

section("Olives triturées fraîches et mises en stock", "Le stockage évite un lancement mais dégrade la qualité.")
olives = (
    prod.groupby("semaine")[["olives_fraiches_t", "olives_stockees_t"]].sum()
    .rename(columns={"olives_fraiches_t": "Traitées fraîches", "olives_stockees_t": "Mises en stock"})
    .reset_index().melt(id_vars="semaine", var_name="Type", value_name="Olives (t)")
)
fig = px.bar(olives, x="semaine", y="Olives (t)", color="Type", barmode="stack",
             color_discrete_sequence=PALETTE_GRAPHIQUES)
fig.update_xaxes(type="category", title="Semaine")
st.plotly_chart(fig, width="stretch")
if float(prod["olives_stockees_t"].sum()) < 0.05:
    a_savoir("Aucune olive stockée : la capacité des lignes suffit chaque semaine (le stockage apparaît en cas de panne ou de manque de main-d'œuvre).")

# ---- 4. Tableau détaillé ----
section("Détail par huilerie et par semaine")
afficher_tableau(
    prod.drop(columns=["huilerie"]),
    formats={
        "olives_fraiches_t": "%.1f", "olives_stockees_t": "%.1f",
        "huile_Q1_t": "%.2f", "huile_Q2_t": "%.2f", "huile_Q3_t": "%.2f",
    },
    hauteur=350,
)
telecharger_csv(prod.drop(columns=["huilerie"]), "production.csv", cle="m3")

pied_page()
