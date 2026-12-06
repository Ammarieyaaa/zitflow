"""Page M3 - Planification de la production (PLM).

A adapter au modele de page du Membre 1 (en-tete, style, session_state) si besoin.
"""
import json
import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))

from modules.m3_production import optimizer  # noqa: E402

OUTPUTS = RACINE / "outputs"
NOMS_QUALITE = {"Q1": "Q1 (0,4 %)", "Q2": "Q2 (1,2 %)", "Q3": "Q3 (2,8 %)"}

st.title("M3 - Planification de la production")
st.caption("PLM : combien d'olives trier tout de suite, combien stocker une semaine, "
           "combien de lignes lancer par huilerie et par semaine.")

# ---------------------------------------------------------------- scenario
scenarios = sorted(p.name for p in OUTPUTS.iterdir() if p.is_dir()) if OUTPUTS.exists() else []
if not scenarios:
    st.warning("Aucun scenario dans outputs/. Lancez d'abord la chaine (page Accueil).")
    st.stop()
defaut = scenarios.index("reference") if "reference" in scenarios else 0
scenario = st.selectbox("Scenario", scenarios, index=defaut)
sortie = OUTPUTS / scenario / "m3_production"

# ---------------------------------------------------------------- resolution
with st.expander("Parametres du solveur"):
    c1, c2 = st.columns(2)
    time_limit = c1.number_input("Limite de temps (s)", 1, 600, 60)
    mip_gap = c2.number_input("MIPGap", 0.0, 0.5, 0.02, 0.005, format="%.3f")

if st.button("Resoudre ce module", type="primary"):
    with st.spinner("Resolution de M3..."):
        optimizer.run(scenario=scenario, params={"TimeLimit": time_limit, "MIPGap": mip_gap})

fichier, fichier_metrics = sortie / "production.csv", sortie / "metrics.json"
if not fichier.exists() or not fichier_metrics.exists():
    st.info("Pas encore de resultat pour ce scenario : cliquez sur « Resoudre ce module ».")
    st.stop()

prod = pd.read_csv(fichier)
met = json.loads(fichier_metrics.read_text(encoding="utf-8"))
ind = met.get("indicateurs", {})

# noms lisibles des huileries (id + ville) si huileries_ouvertes.csv est disponible
etiquette = {s: s for s in prod["id_site"].unique()}
try:
    ouv = pd.read_csv(sorted((OUTPUTS / scenario).rglob("huileries_ouvertes.csv"))[0])
    etiquette.update({r.id_site: f"{r.id_site} {r.ville}" for r in ouv.itertuples()})
except Exception:
    pass
prod["huilerie"] = prod["id_site"].map(etiquette)

# ---------------------------------------------------------------- statut et KPI
statut = met.get("statut", "?")
if statut == "infaisable" or prod.empty:
    st.error("Statut : infaisable. " + " ".join(met.get("hypotheses", [])[:1]))
    st.stop()
(st.success if statut == "optimal" else st.warning)(
    f"Statut : {statut} - resolu en {met.get('temps_resolution_s', 0)} s "
    f"({met.get('nb_variables', 0)} variables, {met.get('nb_contraintes', 0)} contraintes)")

huile = float(ind.get("huile_totale_t", 0))
k = st.columns(5)
k[0].metric("Huile produite", f"{huile:,.0f} t".replace(",", " "))
k[1].metric("Part de Q1", f"{100 * ind.get('huile_Q1_t', 0) / huile:.0f} %" if huile else "-")
k[2].metric("Lignes lancees", int(ind.get("lignes_lancees_total", 0)))
k[3].metric("Olives stockees", f"{ind.get('olives_stockees_total_t', 0):,.0f} t".replace(",", " "))
k[4].metric("Cout de production", f"{ind.get('cout_production_dt', 0):,.0f} DT".replace(",", " "))

non_traitees = float(ind.get("olives_non_traitees_t", 0))
if non_traitees > 0.05:
    st.warning(f"{non_traitees:,.0f} t d'olives n'ont pas pu etre traitees "
               "(lignes ou capacite insuffisantes) : verifier lignes_max de M4.".replace(",", " "))

# ---------------------------------------------------------------- graphiques
g1, g2 = st.columns(2)
with g1:
    st.subheader("Lignes lancees")
    pivot = prod.pivot(index="huilerie", columns="semaine", values="lignes_lancees")
    fig = px.imshow(pivot, text_auto=True, aspect="auto", color_continuous_scale="Blues",
                    labels={"x": "Semaine", "y": "", "color": "Lignes"})
    fig.update_xaxes(type="category")
    st.plotly_chart(fig, use_container_width=True)

with g2:
    st.subheader("Huile produite par qualite")
    choix = st.selectbox("Huilerie", ["Toutes"] + sorted(prod["huilerie"].unique()))
    d = prod if choix == "Toutes" else prod[prod["huilerie"] == choix]
    huile_q = (d.groupby("semaine")[["huile_Q1_t", "huile_Q2_t", "huile_Q3_t"]].sum()
               .rename(columns=lambda c: NOMS_QUALITE[c.split("_")[1]]).reset_index()
               .melt(id_vars="semaine", var_name="Qualite", value_name="Huile (t)"))
    fig = px.bar(huile_q, x="semaine", y="Huile (t)", color="Qualite", barmode="stack")
    fig.update_xaxes(type="category", title="Semaine")
    st.plotly_chart(fig, use_container_width=True)

st.subheader("Olives : fraiches et mises en stock")
olives = (prod.groupby("semaine")[["olives_fraiches_t", "olives_stockees_t"]].sum()
          .rename(columns={"olives_fraiches_t": "Traitees fraiches", "olives_stockees_t": "Mises en stock"})
          .reset_index().melt(id_vars="semaine", var_name="Type", value_name="Olives (t)"))
fig = px.bar(olives, x="semaine", y="Olives (t)", color="Type", barmode="stack")
fig.update_xaxes(type="category", title="Semaine")
st.plotly_chart(fig, use_container_width=True)

# ---------------------------------------------------------------- tableau
st.subheader("Detail par huilerie et par semaine")
st.dataframe(prod.drop(columns=["huilerie"]), use_container_width=True, hide_index=True)
st.download_button("Telecharger production.csv", fichier.read_bytes(), "production.csv", "text/csv")
with st.expander("Hypotheses du modele"):
    for h in met.get("hypotheses", []):
        st.write("- " + h)