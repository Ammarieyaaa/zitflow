"""Page M5 – Mélange des huiles. Responsable : Membre 5 (May)."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import pandas as pd  # noqa: E402
import plotly.express as px  # noqa: E402
import streamlit as st  # noqa: E402

from app.page_modele import (  # noqa: E402
    PALETTE_GRAPHIQUES,
    a_savoir,
    afficher_tableau,
    bouton_resoudre,
    entete_page,
    fmt_decimal,
    fmt_dt,
    kpis_indicateurs,
    lire_donnee_session,
    lire_parametres_session,
    lire_sortie,
    panneau,
    pied_page,
    section,
    telecharger_csv,
    vide,
)
from modules.m5_melange.optimizer import run  # noqa: E402

# Doit être appelé en premier : titre, statut, objectif, temps (lus dans metrics.json)
metrics = entete_page("M5 – Mélange des huiles", membre=5, module="M5")

# ---- 1. Paramètres modifiables ----
section(
    "Paramètres",
    "Ajustez l'acidité maximale de chaque produit et le coût de transport, puis relancez le module.",
)
base = dict(lire_parametres_session())
produits_ref = lire_donnee_session("produits.csv")

with panneau(cle="m5"):
    cols = st.columns(len(produits_ref) + 1)
    acidites_saisies: dict[str, float] = {}
    for idx, row in enumerate(produits_ref.itertuples(index=False)):
        pid = str(row.id_produit)
        with cols[idx]:
            acidites_saisies[pid] = st.number_input(
                f"Acidité max {pid} (%)",
                min_value=0.0,
                max_value=10.0,
                value=float(row.acidite_max_pct),
                step=0.1,
                format="%.2f",
                key=f"m5_acidite_{pid}",
            )
    with cols[-1]:
        cout_tkm_huile = st.number_input(
            "Coût transport huile (DT/t·km)",
            min_value=0.0,
            value=float(base["cout_tkm_huile"]),
            step=0.01,
            format="%.3f",
            key="m5_cout_tkm_huile",
        )

    params = {
        **base,
        "cout_tkm_huile": cout_tkm_huile,
        "acidite_max_pct": acidites_saisies,
    }
    bouton_resoudre(run, params, cle="m5")

# ---- 2. Lecture des résultats ----
melange = lire_sortie("m5_melange", "melange.csv")
produits_finis = lire_sortie("m5_melange", "produits_finis.csv")

if melange is None or produits_finis is None:
    section("Résultats")
    vide()
    pied_page()
    st.stop()

# ---- 3. Indicateurs clés (st.metric + fiche) ----
section("Indicateurs")
ind = (metrics or {}).get("indicateurs") or {}
objectif_val = (metrics or {}).get("objectif")

m_col1, m_col2 = st.columns(2)
with m_col1:
    st.metric(
        "Valeur totale nette (DT)",
        fmt_dt(objectif_val) if objectif_val is not None else "—",
    )
with m_col2:
    part_ev = ind.get("part_EV_pct")
    st.metric(
        "Part d'extra vierge (%)",
        f"{fmt_decimal(part_ev, 2)} %" if part_ev is not None else "—",
    )

kpis_indicateurs(
    metrics,
    {
        "volume_EV_t": "Volume Extra Vierge (t)",
        "volume_V_t": "Volume Vierge (t)",
        "volume_VC_t": "Volume Vierge Courante (t)",
        "valeur_brute_dt": "Valeur brute des produits (DT)",
        "cout_transport_huile_dt": "Coût transport huile vers usine (DT)",
    },
)

if melange.empty or produits_finis.empty:
    section("Résultats détaillés")
    vide("Aucune quantité mélangée pour ce jeu de paramètres (modèle infaisable ou production vide).")
    pied_page()
    st.stop()

# ---- 4. Graphique 1 : composition de chaque produit par qualité (barres empilées) ----
section("Composition des produits par qualité", "Tonnes d'huile Q1, Q2 et Q3 assemblées sur l'horizon.")
comp = melange.groupby(["id_produit", "id_qualite"], as_index=False)["quantite_t"].sum()
fig_comp = px.bar(
    comp,
    x="id_produit",
    y="quantite_t",
    color="id_qualite",
    barmode="stack",
    color_discrete_sequence=PALETTE_GRAPHIQUES,
    labels={
        "id_produit": "Produit",
        "quantite_t": "Quantité (t)",
        "id_qualite": "Qualité d'huile",
    },
)
st.plotly_chart(fig_comp, use_container_width=True)

# ---- 5. Graphique 2 : acidité obtenue face à la norme de chaque produit ----
section("Acidité obtenue face à la norme", "Comparaison entre l'acidité moyenne pondérée obtenue et la limite maximale.")
lignes_acid = []
for row in produits_ref.itertuples(index=False):
    pid = str(row.id_produit)
    sous = produits_finis[produits_finis["id_produit"] == pid]
    vol_tot = float(sous["volume_t"].sum()) if not sous.empty else 0.0
    acid_moy = float((sous["volume_t"] * sous["acidite_pct"]).sum() / vol_tot) if vol_tot > 0 else 0.0
    norme = float(acidites_saisies.get(pid, row.acidite_max_pct))
    lignes_acid.append({"id_produit": pid, "Mesure": "Acidité obtenue (%)", "acidite_pct": round(acid_moy, 4)})
    lignes_acid.append({"id_produit": pid, "Mesure": "Norme maximale (%)", "acidite_pct": norme})

df_acid = pd.DataFrame(lignes_acid)
fig_acid = px.bar(
    df_acid,
    x="id_produit",
    y="acidite_pct",
    color="Mesure",
    barmode="group",
    color_discrete_sequence=[PALETTE_GRAPHIQUES[2], PALETTE_GRAPHIQUES[1]],
    labels={"id_produit": "Produit", "acidite_pct": "Acidité (%)", "Mesure": ""},
)
st.plotly_chart(fig_acid, use_container_width=True)
a_savoir(
    "L'optimiseur sature généralement la contrainte d'acidité maximale de l'extra vierge pour maximiser "
    "le volume vendu au prix le plus élevé en incorporant autant de Q2/Q3 que le permet la qualité Q1."
)

# ---- 6. Tableau produits_finis ----
section("Tableau des produits finis", "Volumes et acidités hebdomadaires produits (produits_finis.csv).")
afficher_tableau(
    produits_finis,
    formats={"semaine": "%.0f", "volume_t": "%.2f", "acidite_pct": "%.3f"},
    hauteur=300
)
telecharger_csv(produits_finis, "produits_finis.csv", cle="m5_finis")

pied_page()
