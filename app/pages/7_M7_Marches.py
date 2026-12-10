"""Page M7 – Allocation aux marchés. Responsable : Membre 7."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import plotly.express as px  # noqa: E402
import streamlit as st  # noqa: E402

from app.page_modele import (C, PALETTE_GRAPHIQUES, a_savoir, bouton_resoudre, entete_page,  # noqa: E402
                             fiche, kpis_indicateurs, lire_donnee_session, lire_parametres_session,
                             lire_sortie, panneau, pied_page, section, vide)
from modules.m7_marches.optimizer import run  # noqa: E402

# Doit être appelé en premier : titre, statut, objectif, temps (lus dans metrics.json)
metrics = entete_page("M7 – Allocation aux marchés", membre=7, module="M7")

# ---- 1. Paramètres modifiables ----
section("Paramètres", "Modifiez un paramètre puis relancez le module.")
base = dict(lire_parametres_session())      # dictionnaire COMPLET : run() ne recharge pas le fichier
with panneau(cle="m7"):
    c1, c2 = st.columns(2)
    with c1:
        kappa = st.number_input("Coût de stockage (DT/t/semaine)", min_value=0.0,
                                value=float(base["cout_stock_huile_dt_t"]), step=1.0)
    with c2:
        pi_manque = st.number_input("Pénalité par tonne de contrat non honoré (DT/t)", min_value=0.0,
                                    value=float(base["penalite_manque_contrat_dt_t"]), step=500.0)
    params = {**base, "cout_stock_huile_dt_t": kappa, "penalite_manque_contrat_dt_t": pi_manque}
    bouton_resoudre(run, params, cle="m7")   # lance run(), puis recharge la page

# ---- 2. Résultats ----
ventes = lire_sortie("m7_marches", "ventes.csv")
manques = lire_sortie("m7_marches", "manques.csv")
if ventes is None or manques is None:
    section("Résultats")
    vide()
    pied_page()
    st.stop()

section("Indicateurs")
kpis_indicateurs(metrics, {"recette_dt": "Recette (DT)",
                           "marge_dt": "Marge après transport (DT)",
                           "volume_vendu_t": "Volume vendu (t)",
                           "manque_total_t": "Manque sur contrats (t)",
                           "contrats_honores": "Contrats honorés (marché × semaine)",
                           "contrats_total": "Contrats à honorer (marché × semaine)"})

section("Ventes par marché", "Barres empilées : une couleur par format de vente.")
par_marche = ventes.groupby(["id_marche", "id_format"], as_index=False)["volume_t"].sum()
fig = px.bar(par_marche, x="id_marche", y="volume_t", color="id_format", barmode="stack",
             color_discrete_sequence=PALETTE_GRAPHIQUES,
             labels={"id_marche": "Marché", "volume_t": "Volume vendu (t)", "id_format": "Format"})
st.plotly_chart(fig, use_container_width=True)

section("Contrats minimum", "Vert : honoré toutes les semaines. Rouge : manque sur au moins une semaine.")
marches = lire_donnee_session("marches.csv").set_index("id_marche")
lignes = []
for m, r in marches.iterrows():
    if float(r["contrat_min_t_sem"]) <= 0:
        continue                                   # pas de contrat sur ce marché (FR, CN)
    manque = float(manques.loc[manques["id_marche"] == m, "manque_t"].sum())
    if manque > 1e-6:
        etat = f'<span style="color:{C["rouge"]}">Manque {manque:.1f} t</span>'
    else:
        etat = f'<span style="color:{C["vert"]}">Honoré</span>'
    lignes.append((f'{r["nom"]} (contrat {float(r["contrat_min_t_sem"]):.0f} t/sem)', etat))
if lignes:
    fiche(lignes)

total = (metrics or {}).get("indicateurs", {}).get("manque_total_t", 0)
if total and total > 0:
    a_savoir(f"{total:.1f} t de contrats ne sont pas honorées : il n'y a pas assez de produit conditionné. "
             "L'orchestrateur relancerait M1 avec un budget d'ouverture augmenté de 10 % (boucle 1).")
else:
    a_savoir("Tous les contrats minimum sont honorés : la boucle 1 n'est pas déclenchée.")

pied_page()