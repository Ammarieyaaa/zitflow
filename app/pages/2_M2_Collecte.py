"""Page M2 – Collecte des olives.

"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from app.page_modele import (
    PALETTE_GRAPHIQUES,
    a_savoir,
    afficher_tableau,
    bouton_resoudre,
    encart,
    entete_page,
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
from modules.m2_collecte.optimizer import run


def _fmt_num(val: float, decimals: int = 1, suffix: str = "") -> str:
    """Formate un nombre avec espace comme séparateur de milliers."""
    formatted = f"{val:,.{decimals}f}".replace(",", " ")
    return f"{formatted}{suffix}"


# ============================================================
# 1. EN-TÊTE ET PARAMÈTRES MODIFIABLES
# ============================================================

metrics = entete_page("M2 – Collecte des olives", membre=2, module="M2")

base = dict(lire_parametres_session())
init_penalite = float(base.get("penalite_olive_perdue_dt_t", 0.0))
init_cout_tkm = float(base.get("cout_tkm_olives", 0.0))
init_dmax = float(base.get("distance_max_km", 0.0))
jours = int(base.get("jours_semaine", 7) or 7)

section("Paramètres de collecte", "Modifiez les paramètres puis relancez le modèle d'optimisation.")

with panneau(cle="m2"):
    c1, c2, c3 = st.columns(3)
    with c1:
        penalite = st.number_input(
            "Pénalité par tonne perdue (DT/t)",
            min_value=0.0,
            value=init_penalite,
            step=100.0,
        )
    with c2:
        cout_tkm = st.number_input(
            "Coût de transport (DT/t·km)",
            min_value=0.0,
            value=init_cout_tkm,
            step=0.01,
            format="%.3f",
        )
    with c3:
        dmax = st.number_input(
            "Distance maximale (km)",
            min_value=0.0,
            value=init_dmax,
            step=10.0,
        )

    params = {
        **base,
        "penalite_olive_perdue_dt_t": penalite,
        "cout_tkm_olives": cout_tkm,
        "distance_max_km": dmax,
    }
    bouton_resoudre(run, params, cle="m2_resoudre")

if (penalite, cout_tkm, dmax) != (init_penalite, init_cout_tkm, init_dmax):
    encart(
        "Les paramètres ont été modifiés. Les résultats affichés correspondent au dernier "
        "calcul effectué. Cliquez sur « Résoudre ce module » pour les actualiser.",
        "attention",
    )


# ============================================================
# 2. CHARGEMENT ET NORMALISATION DES DONNÉES
# ============================================================

collecte_raw = lire_sortie("m2_collecte", "collecte.csv")
pertes_raw = lire_sortie("m2_collecte", "olives_perdues.csv")
huileries_raw = lire_sortie("m1_localisation", "huileries_ouvertes.csv")
zones_raw = lire_donnee_session("zones.csv")

if collecte_raw is None or pertes_raw is None:
    section("Résultats")
    vide()
    pied_page()
    st.stop()

collecte = collecte_raw.copy()
pertes = pertes_raw.copy()

collecte["olives_t"] = pd.to_numeric(collecte["olives_t"], errors="coerce").fillna(0.0)
pertes["olives_perdues_t"] = pd.to_numeric(pertes["olives_perdues_t"], errors="coerce").fillna(0.0)

if "semaine" in collecte.columns:
    collecte["semaine"] = pd.to_numeric(collecte["semaine"], errors="coerce")
if "semaine" in pertes.columns:
    pertes["semaine"] = pd.to_numeric(pertes["semaine"], errors="coerce")

huileries = huileries_raw.copy() if huileries_raw is not None else None
zones = zones_raw.copy() if zones_raw is not None else None

if huileries is not None and not huileries.empty and "capacite_t_jour" in huileries.columns:
    huileries["capacite_t_jour"] = pd.to_numeric(huileries["capacite_t_jour"], errors="coerce").fillna(0.0)


# ============================================================
# 3. CALCUL DES INDICATEURS SYNTHÉTIQUES
# ============================================================

total_collecte = float(collecte["olives_t"].sum())
total_perdu = float(pertes["olives_perdues_t"].sum())
total_recolte = total_collecte + total_perdu

pct_collecte = (100.0 * total_collecte / total_recolte) if total_recolte > 0 else 0.0
pct_perdu = (100.0 * total_perdu / total_recolte) if total_recolte > 0 else 0.0

semaines_collecte = set(collecte["semaine"].dropna().unique()) if "semaine" in collecte.columns else set()
semaines_pertes = set(pertes["semaine"].dropna().unique()) if "semaine" in pertes.columns else set()
nb_semaines = max(1, len(semaines_collecte | semaines_pertes))

indicateurs = (metrics or {}).get("indicateurs", {})
cout_transport = float(indicateurs.get("cout_transport_dt", 0.0) or 0.0)
cout_penalites = float(indicateurs.get("cout_penalites_dt", 0.0) or 0.0)
cout_total = cout_transport + cout_penalites

cap_hebdo = {}
if huileries is not None and not huileries.empty and {"id_site", "capacite_t_jour"}.issubset(huileries.columns):
    for r in huileries.itertuples(index=False):
        cap_hebdo[str(r.id_site)] = jours * float(r.capacite_t_jour)

cap_totale_hebdo = sum(cap_hebdo.values())


# ============================================================
# 4. ONGLETS D'ANALYSE
# ============================================================

onglet1, onglet2, onglet3, onglet4, onglet5 = st.tabs([
    "Vue générale",
    "Flux et carte",
    "Analyse des pertes",
    "Huileries",
    "Données et exports",
])


# ---- ONGLET 1 : VUE GÉNÉRALE ----
with onglet1:
    section("Tableau de bord de la collecte", "Synthèse des décisions prises par le modèle d'optimisation.")

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Récolte totale", _fmt_num(total_recolte, 1, " t"))
    k2.metric("Olives collectées", _fmt_num(total_collecte, 1, " t"), f"{pct_collecte:.2f} %")
    k3.metric("Olives perdues", _fmt_num(total_perdu, 1, " t"), f"{pct_perdu:.2f} %", delta_color="inverse")
    k4.metric("Coût total", _fmt_num(cout_total, 0, " DT"))

    st.divider()

    section("Décomposition du coût", "Le modèle minimise les coûts de transport et les pénalités de pertes.")
    c1, c2 = st.columns(2)
    c1.metric("Coût de transport", _fmt_num(cout_transport, 0, " DT"))
    c2.metric("Coût des pénalités", _fmt_num(cout_penalites, 0, " DT"))

    gauche, droite = st.columns(2)

    with gauche:
        section("Répartition de la récolte")
        fig_pie = go.Figure(
            data=[
                go.Pie(
                    labels=["Olives collectées", "Olives perdues"],
                    values=[total_collecte, total_perdu],
                    hole=0.55,
                    marker=dict(colors=["#269B68", "#DC6262"]),
                    textinfo="label+percent",
                    hovertemplate="%{label}<br>%{value:.1f} tonnes<br>%{percent}<extra></extra>",
                )
            ]
        )
        fig_pie.update_layout(height=340, showlegend=False, margin=dict(t=20, b=20, l=10, r=10))
        st.plotly_chart(fig_pie, use_container_width=True)

    with droite:
        section("Répartition des coûts")
        fig_cout = go.Figure(
            go.Bar(
                x=["Transport", "Pénalités"],
                y=[cout_transport, cout_penalites],
                marker_color=["#3986B8", "#DC6262"],
                text=[_fmt_num(cout_transport, 0, " DT"), _fmt_num(cout_penalites, 0, " DT")],
                textposition="auto",
            )
        )
        fig_cout.update_layout(
            height=340,
            yaxis_title="Coût (DT)",
            margin=dict(t=20, b=20, l=10, r=10),
        )
        st.plotly_chart(fig_cout, use_container_width=True)

    section("Indicateurs détaillés du modèle")
    kpis_indicateurs(
        metrics,
        {
            "olives_perdues_t": "Olives perdues (t)",
            "olives_perdues_pct": "Part de la récolte perdue (%)",
            "cout_transport_dt": "Coût de transport (DT)",
            "cout_penalites_dt": "Coût des pénalités (DT)",
        },
    )
    st.caption("Les indicateurs proviennent du dernier calcul enregistré dans metrics.json.")


# ---- ONGLET 2 : FLUX ET CARTE ----
with onglet2:
    section("Flux de collecte", "Quantités transportées vers chaque huilerie ouverte par semaine.")

    semaines_dispos = sorted(int(s) for s in collecte["semaine"].dropna().unique()) if "semaine" in collecte.columns else []
    filtre_semaine = st.selectbox(
        "Périmètre d'analyse",
        options=["Toutes les semaines"] + [f"Semaine {s}" for s in semaines_dispos],
        index=0,
    )

    if filtre_semaine == "Toutes les semaines":
        collecte_vue = collecte
    else:
        num_sem = int(filtre_semaine.replace("Semaine ", ""))
        collecte_vue = collecte[collecte["semaine"] == num_sem]

    recu = collecte_vue.groupby(["semaine", "id_site"], as_index=False)["olives_t"].sum()
    fig_flux = px.bar(
        recu,
        x="semaine",
        y="olives_t",
        color="id_site",
        barmode="stack",
        color_discrete_sequence=PALETTE_GRAPHIQUES,
        labels={"semaine": "Semaine", "olives_t": "Olives reçues (t)", "id_site": "Huilerie"},
        title="Tonnes reçues par huilerie et par semaine",
    )

    if cap_totale_hebdo > 0:
        fig_flux.add_hline(
            y=cap_totale_hebdo,
            line_dash="dash",
            line_color="#DC6262",
            annotation_text=f"Capacité hebdomadaire : {_fmt_num(cap_totale_hebdo, 0, ' t/sem.')}",
        )

    fig_flux.update_layout(height=440, legend_title="Huileries", xaxis=dict(dtick=1))
    st.plotly_chart(fig_flux, use_container_width=True)

    st.divider()

    section(
        "Carte géographique des flux",
        "Trajets reliant les zones de récolte aux huileries ouvertes.",
    )

    has_zones_geo = (
        zones is not None
        and not zones.empty
        and {"id_zone", "lat", "lon"}.issubset(zones.columns)
    )
    has_sites_geo = (
        huileries is not None
        and not huileries.empty
        and {"id_site", "lat", "lon"}.issubset(huileries.columns)
    )

    if has_zones_geo and has_sites_geo and not collecte_vue.empty:
        zmap = zones.copy()
        hmap = huileries.copy()
        zmap["id_zone"] = zmap["id_zone"].astype(str)
        hmap["id_site"] = hmap["id_site"].astype(str)
        if "nom" not in zmap.columns:
            zmap["nom"] = zmap["id_zone"]

        flux = (
            collecte_vue.assign(
                id_zone=collecte_vue["id_zone"].astype(str),
                id_site=collecte_vue["id_site"].astype(str),
            )
            .groupby(["id_zone", "id_site"], as_index=False)["olives_t"]
            .sum()
        )
        flux = flux[flux["olives_t"] > 1e-6]

        flux = flux.merge(zmap[["id_zone", "nom", "lat", "lon"]], on="id_zone", how="inner")
        flux = flux.merge(hmap[["id_site", "lat", "lon"]], on="id_site", how="inner", suffixes=("_zone", "_site"))

        carte = go.Figure()

        for i, r in enumerate(flux.itertuples(index=False)):
            carte.add_trace(
                go.Scattergeo(
                    lat=[r.lat_zone, r.lat_site],
                    lon=[r.lon_zone, r.lon_site],
                    mode="lines",
                    line=dict(
                        width=max(1.0, min(7.0, float(r.olives_t) / 500.0)),
                        color=PALETTE_GRAPHIQUES[i % len(PALETTE_GRAPHIQUES)],
                    ),
                    opacity=0.6,
                    showlegend=False,
                    hovertemplate=(
                        f"Zone : {r.nom}<br>"
                        f"Huilerie : {r.id_site}<br>"
                        f"Quantité : {float(r.olives_t):.1f} t<extra></extra>"
                    ),
                )
            )

        carte.add_trace(
            go.Scattergeo(
                lat=zmap["lat"],
                lon=zmap["lon"],
                text=zmap["nom"],
                customdata=zmap["id_zone"],
                mode="markers+text",
                textposition="top center",
                name="Zones de récolte",
                marker=dict(size=9, color="#3986B8", symbol="circle", line=dict(width=1, color="white")),
                hovertemplate="Zone : %{customdata}<br>%{text}<extra></extra>",
            )
        )

        carte.add_trace(
            go.Scattergeo(
                lat=hmap["lat"],
                lon=hmap["lon"],
                text=hmap["id_site"],
                mode="markers+text",
                textposition="bottom center",
                name="Huileries ouvertes",
                marker=dict(size=13, color="#269B68", symbol="square", line=dict(width=1, color="white")),
                hovertemplate="Huilerie : %{text}<extra></extra>",
            )
        )

        carte.update_geos(
            scope="africa",
            fitbounds="locations",
            showcountries=True,
            showland=True,
            landcolor="#E9EDE8",
            countrycolor="#AAB5AA",
            showocean=True,
            oceancolor="#EAF3F8",
            bgcolor="rgba(0,0,0,0)",
        )
        carte.update_layout(
            height=550,
            margin=dict(t=10, b=10, l=0, r=0),
            legend=dict(orientation="h", yanchor="bottom", y=0.01),
        )
        st.plotly_chart(carte, use_container_width=True)
        st.caption("L'épaisseur des segments reflète le volume transporté sur le périmètre sélectionné.")
    else:
        a_savoir(
            "Carte indisponible : les coordonnées (lat, lon) des zones et des huileries ouvertes "
            "ainsi que des flux non nuls sont nécessaires."
        )


# ---- ONGLET 3 : ANALYSE DES PERTES ----
with onglet3:
    section(
        "Analyse des olives perdues",
        "Identification des zones et semaines où une partie de la récolte n'a pas été collectée.",
    )

    perdues = pertes[pertes["olives_perdues_t"] > 1e-6].copy()

    if perdues.empty:
        a_savoir("Aucune olive perdue : les huileries ouvertes absorbent toute la récolte chaque semaine.")
    else:
        if zones is not None and not zones.empty and {"id_zone", "nom"}.issubset(zones.columns):
            z_nom = zones[["id_zone", "nom"]].copy()
            z_nom["id_zone"] = z_nom["id_zone"].astype(str)
            detail = perdues.assign(id_zone=perdues["id_zone"].astype(str)).merge(
                z_nom, on="id_zone", how="left"
            )
            detail["Zone"] = detail["nom"].fillna(detail["id_zone"])
        else:
            detail = perdues.assign(id_zone=perdues["id_zone"].astype(str))
            detail["Zone"] = detail["id_zone"]

        detail = detail[["id_zone", "Zone", "semaine", "olives_perdues_t"]]

        par_semaine = detail.groupby("semaine", as_index=False)["olives_perdues_t"].sum()
        par_zone = (
            detail.groupby("Zone", as_index=False)["olives_perdues_t"]
            .sum()
            .sort_values("olives_perdues_t", ascending=True)
        )

        g1, g2 = st.columns(2)
        with g1:
            section("Pertes par semaine")
            f1 = px.bar(
                par_semaine,
                x="semaine",
                y="olives_perdues_t",
                color_discrete_sequence=["#DC6262"],
                labels={"semaine": "Semaine", "olives_perdues_t": "Pertes (t)"},
            )
            f1.update_xaxes(dtick=1)
            f1.update_layout(height=360)
            st.plotly_chart(f1, use_container_width=True)

        with g2:
            section("Pertes par zone")
            f2 = px.bar(
                par_zone,
                x="olives_perdues_t",
                y="Zone",
                orientation="h",
                color_discrete_sequence=["#D99A47"],
                labels={"Zone": "Zone", "olives_perdues_t": "Pertes (t)"},
            )
            f2.update_layout(height=360)
            st.plotly_chart(f2, use_container_width=True)

        section("Détail des pertes", "Seules les lignes non nulles sont affichées.")
        afficher_tableau(
            detail.sort_values("olives_perdues_t", ascending=False),
            formats={"olives_perdues_t": "%.2f"},
            hauteur=340,
        )

        semaines_liste = ", ".join(str(int(s)) for s in sorted(detail["semaine"].dropna().unique()))
        msg = f"Les pertes apparaissent aux semaines {semaines_liste}."
        if cap_totale_hebdo > 0:
            msg += (
                f" La capacité hebdomadaire des huileries ouvertes est de "
                f"{_fmt_num(cap_totale_hebdo, 0, ' t')} (capacité journalière × {jours} jours)."
            )
        a_savoir(msg)


# ---- ONGLET 4 : ANALYSE DES HUILERIES ----
with onglet4:
    section(
        "Performance des huileries ouvertes",
        "Comparaison entre la capacité disponible et les quantités reçues.",
    )

    if huileries is None or huileries.empty:
        vide()
    else:
        total_site = (
            collecte.assign(id_site=collecte["id_site"].astype(str))
            .groupby("id_site")["olives_t"]
            .sum()
            .to_dict()
        )

        lignes = []
        for r in huileries.itertuples(index=False):
            site_id = str(r.id_site)
            recu_s = float(total_site.get(site_id, 0.0))
            cap_jour = float(getattr(r, "capacite_t_jour", 0.0))
            cap_sem = jours * cap_jour
            cap_periode = cap_sem * nb_semaines
            utilisation = (100.0 * recu_s / cap_periode) if cap_periode > 0 else 0.0

            lignes.append({
                "Huilerie": site_id,
                "Ville": getattr(r, "ville", ""),
                "Capacité (t/jour)": cap_jour,
                "Capacité (t/semaine)": cap_sem,
                "Reçu total (t)": recu_s,
                "Utilisation (%)": utilisation,
            })

        tableau_h = pd.DataFrame(lignes)

        c1, c2, c3 = st.columns(3)
        c1.metric("Huileries ouvertes", len(huileries))
        c2.metric("Capacité hebdomadaire", _fmt_num(cap_totale_hebdo, 0, " t"))
        c3.metric("Capacité sur la période", _fmt_num(cap_totale_hebdo * nb_semaines, 0, " t"))

        st.divider()

        section("Taux d'utilisation par huilerie")
        fig_h = px.bar(
            tableau_h.sort_values("Utilisation (%)"),
            x="Utilisation (%)",
            y="Huilerie",
            orientation="h",
            color="Utilisation (%)",
            color_continuous_scale=["#7DBB99", "#E4B45D", "#D66B63"],
            text="Utilisation (%)",
            labels={"Utilisation (%)": "Taux d'utilisation (%)", "Huilerie": "Huilerie"},)
        fig_h.update_layout(height=390, coloraxis_showscale=False)
        fig_h.update_traces(texttemplate="%{text:.1f} %", textposition="outside")
        st.plotly_chart(fig_h, use_container_width=True)

        section("Capacité et réception par huilerie")
        afficher_tableau(
            tableau_h,
            formats={
                "Capacité (t/jour)": "%.1f",
                "Capacité (t/semaine)": "%.1f",
                "Reçu total (t)": "%.1f",
                "Utilisation (%)": "%.1f",
            },
            hauteur=340,
        )

        a_savoir(
            f"La capacité hebdomadaire correspond à la capacité journalière × {jours} jours. "
            "Le taux d'utilisation rapporte les olives reçues sur la période à la capacité totale disponible."
        )


# ---- ONGLET 5 : DONNÉES ET EXPORTS ----
with onglet5:
    section("Fichiers produits par M2", "Ces résultats alimentent ensuite le module M3 – Production.")

    section("1. collecte.csv")
    st.write("Quantités envoyées de chaque zone vers chaque huilerie pour chaque semaine.")
    afficher_tableau(collecte, formats={"olives_t": "%.2f"}, hauteur=320)
    telecharger_csv(collecte, "collecte.csv", cle="m2_dl_collecte")

    st.divider()

    section("2. olives_perdues.csv")
    st.write("Quantités d'olives non collectées par zone et par semaine.")
    afficher_tableau(pertes, formats={"olives_perdues_t": "%.2f"}, hauteur=320)
    telecharger_csv(pertes, "olives_perdues.csv", cle="m2_dl_pertes")

    st.divider()

    section("3. Hypothèses et paramètres actifs")
    with st.expander("Afficher les hypothèses du modèle"):
        st.markdown(
            f"""
- **Coût de transport :** {cout_tkm} DT/t·km
- **Pénalité par tonne perdue :** {penalite} DT/t
- **Distance maximale autorisée :** {dmax} km
- **Jours ouvrés par semaine :** {jours}
- **Capacité hebdomadaire :** `jours_semaine × capacité_journalière`
- **Bilan de récolte :** chaque tonne d'olives est soit collectée, soit perdue.
- **Contrainte de distance :** aucun flux n'est autorisé au-delà de la distance maximale.
"""
        )

    st.divider()

    section("4. Informations du solveur")
    if metrics:
        s1, s2, s3 = st.columns(3)
        s1.metric("Statut", str(metrics.get("statut", "N/A")))
        s2.metric("Objectif", str(metrics.get("objectif", "N/A")))
        s3.metric("Temps (s)", str(metrics.get("temps_resolution_s", "N/A")))

        st.write(f"**Variables :** {metrics.get('nb_variables', 'Non disponible')}")
        st.write(f"**Contraintes :** {metrics.get('nb_contraintes', 'Non disponible')}")
    else:
        a_savoir("Aucune métrique de solveur disponible pour le moment.")


# ============================================================
# 5. PIED DE PAGE
# ============================================================

pied_page()