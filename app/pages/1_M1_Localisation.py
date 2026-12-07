"""ZitFlow - Page M1 : Localisation des huileries (PLNE).

Aide à la décision : budget d'ouverture -> huileries ouvertes, rattachement des zones, coûts.
Lit outputs/<scénario>/m1_localisation/ (mocks/ en secours) ; le bouton relance M1 avec le budget choisi.
Mise en page : paramètres, indicateurs, carte Folium (gauche) + 2 graphiques Plotly (droite), tableaux en onglets.
"""
from __future__ import annotations

import html as _html
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from app.page_modele import (  # noqa: E402
    C, COULEURS_CARTE, a_savoir, afficher_carte, afficher_tableau, bouton_resoudre, entete_page,
    fmt_decimal, fmt_dt, fmt_nombre, kpis_indicateurs, lire_donnee_session, lire_parametres_session,
    lire_sortie, panneau, pied_page, section, telecharger_csv, vide,
)
from modules.m1_localisation.optimizer import run  # noqa: E402

DOSSIER = "m1_localisation"
HAUTEUR_CARTE = 520
HAUTEUR_GRAPHIQUE = 255
BUDGET_MIN, BUDGET_MAX, BUDGET_PAS = 300_000, 1_500_000, 20_000
SEUIL_TENSION_PCT = 90  # au-delà, la barre d'utilisation passe en or


# --------------------------------------------------------------------------- #
# Données : sorties du module enrichies avec les entrées (zones, sites, paramètres)
# --------------------------------------------------------------------------- #
def _enrichir(huileries: pd.DataFrame, affectation: pd.DataFrame, zones: pd.DataFrame,
              sites: pd.DataFrame, params: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Ajoute le tonnage reçu et le taux d'utilisation (huileries), le coût de transport par zone (affectation)."""
    jours = float(params["jours_saison"])
    cout_tkm = float(params["cout_tkm_olives"])

    ref_zones = zones[["id_zone", "nom", "apport_t"]].rename(columns={"nom": "nom_zone"})
    aff = affectation.merge(ref_zones, on="id_zone", how="left")
    aff["ville"] = aff["id_site"].map(dict(zip(sites["id_site"], sites["ville"])))
    aff["cout_transport_dt"] = cout_tkm * aff["apport_t"] * aff["distance_km"]
    aff = aff[["id_zone", "nom_zone", "id_site", "ville", "apport_t", "distance_km", "cout_transport_dt"]]

    recu = aff.groupby("id_site")["apport_t"].sum()
    hui = huileries.copy()
    hui["olives_recues_t"] = hui["id_site"].map(recu).fillna(0.0)
    hui["capacite_saison_t"] = hui["capacite_t_jour"] * jours
    hui["taux_utilisation_pct"] = 100.0 * hui["olives_recues_t"] / hui["capacite_saison_t"]
    return hui, aff


# --------------------------------------------------------------------------- #
# Carte Folium
# --------------------------------------------------------------------------- #
def _legende_html() -> str:
    def ligne(couleur: str, taille: int, texte: str, trait: bool = False) -> str:
        if trait:
            pastille = f'<span style="display:inline-block;width:18px;height:0;border-top:2px solid {couleur};margin-right:8px;vertical-align:middle"></span>'
        else:
            pastille = (f'<span style="display:inline-block;width:{taille}px;height:{taille}px;border-radius:50%;'
                        f'background:{couleur};margin:0 {10 - taille // 2}px 0 {9 - taille // 2}px;vertical-align:middle"></span>')
        return f'<div style="margin:3px 0;white-space:nowrap">{pastille}{texte}</div>'

    return (
        '<div style="position:fixed;bottom:22px;left:12px;z-index:9999;background:rgba(255,255,255,.94);'
        f'border:1px solid {C["bord"]};border-radius:8px;padding:8px 12px 6px 6px;'
        f'font:600 12px \'Nunito Sans\',system-ui,sans-serif;color:{C["texte"]};box-shadow:0 1px 4px rgba(0,0,0,.15)">'
        + ligne(COULEURS_CARTE["ouvert"], 14, "Huilerie ouverte")
        + ligne(COULEURS_CARTE["ferme"], 8, "Site candidat fermé")
        + ligne(COULEURS_CARTE["zone"], 8, "Zone de récolte")
        + ligne(COULEURS_CARTE["lien"], 0, "Zone → huilerie", trait=True)
        + "</div>"
    )


def _construire_carte(zones: pd.DataFrame, sites: pd.DataFrame, huileries: pd.DataFrame, aff: pd.DataFrame):
    import folium

    esc = _html.escape
    ouverts = set(huileries["id_site"])
    coord_site = {r.id_site: (r.lat, r.lon) for r in sites.itertuples()}
    coord_zone = {r.id_zone: (r.lat, r.lon) for r in zones.itertuples()}
    centre_lon = float(sites["lon"].mean())

    carte = folium.Map(location=[35.5, 10.2], zoom_start=7, tiles="OpenStreetMap", control_scale=True)

    # 1. Sites candidats fermés : petits points gris discrets
    for r in sites.itertuples():
        if r.id_site in ouverts:
            continue
        detail = (f"<b>{esc(str(r.ville))}</b> ({esc(str(r.id_site))}) · fermé<br>"
                  f"Capacité : {fmt_nombre(r.capacite_t_jour)} t/jour<br>"
                  f"Lignes : {fmt_nombre(r.nb_lignes)}<br>Coût fixe : {fmt_dt(r.cout_fixe_dt)}")
        folium.CircleMarker(
            [r.lat, r.lon], radius=5, color="#FFFFFF", weight=1, fill=True, fill_color=COULEURS_CARTE["ferme"],
            fill_opacity=0.9, tooltip=f"{esc(str(r.ville))} · fermé", popup=folium.Popup(detail, max_width=240),
        ).add_to(carte)

    # 2. Lignes zone -> huilerie (épaisseur selon le tonnage), infobulle au survol
    apport_max = float(aff["apport_t"].max()) if len(aff) and aff["apport_t"].notna().any() else 1.0
    for r in aff.itertuples():
        if r.id_zone not in coord_zone or r.id_site not in coord_site or not r.distance_km:
            continue  # zone située sur le site même : pas de trait à tracer
        tonnes = 0.0 if pd.isna(r.apport_t) else float(r.apport_t)
        folium.PolyLine(
            [coord_zone[r.id_zone], coord_site[r.id_site]], color=COULEURS_CARTE["lien"], opacity=0.75,
            weight=1.6 + 2.6 * tonnes / apport_max,
            tooltip=f"{esc(str(r.nom_zone))} → {esc(str(r.ville))} : {fmt_decimal(r.distance_km, 0)} km · {fmt_nombre(tonnes)} t",
        ).add_to(carte)

    # 3. Huileries ouvertes : cercles verts avec étiquette compacte (côté choisi pour limiter les chevauchements)
    style_etiquette = (f"background:#FFFFFF;border:1px solid {COULEURS_CARTE['ouvert']};border-radius:4px;"
                       f"padding:0 5px;font:700 11px 'Nunito Sans',system-ui,sans-serif;color:{C['olive_fonce']};")
    for r in huileries.itertuples():
        cote = "left" if r.lon < centre_lon else "right"
        folium.CircleMarker(
            [r.lat, r.lon], radius=11, color="#FFFFFF", weight=2, fill=True,
            fill_color=COULEURS_CARTE["ouvert"], fill_opacity=0.95,
            tooltip=folium.Tooltip(esc(str(r.ville)), permanent=True, direction=cote, offset=(-12 if cote == "left" else 12, 0),
                                   style=style_etiquette),
            popup=folium.Popup(
                f"<b>{esc(str(r.ville))}</b> ({esc(str(r.id_site))}) · ouverte<br>"
                f"Reçoit : {fmt_nombre(r.olives_recues_t)} t<br>"
                f"Utilisation : {fmt_decimal(r.taux_utilisation_pct, 1)} %<br>"
                f"Coût fixe : {fmt_dt(r.cout_fixe_dt)}", max_width=240),
        ).add_to(carte)

    # 4. Zones de récolte : points dorés au-dessus, avec le tonnage
    for r in zones.itertuples():
        folium.CircleMarker(
            [r.lat, r.lon], radius=4, color=C["olive_fonce"], weight=1, fill=True,
            fill_color=COULEURS_CARTE["zone"], fill_opacity=1,
            tooltip=f"{esc(str(r.nom))} · {fmt_nombre(r.apport_t)} t",
        ).add_to(carte)

    # Légende flottante et cadrage sur la Tunisie utile (supprime le vide autour)
    carte.get_root().html.add_child(folium.Element(_legende_html()))
    points = [[float(a), float(b)] for a, b in zip(list(zones["lat"]) + list(sites["lat"]), list(zones["lon"]) + list(sites["lon"]))]
    carte.fit_bounds([[min(p[0] for p in points), min(p[1] for p in points)],
                      [max(p[0] for p in points), max(p[1] for p in points)]], padding=(30, 30))
    return carte


# --------------------------------------------------------------------------- #
# Graphiques Plotly
# --------------------------------------------------------------------------- #
def _mise_en_forme(fig, titre: str):
    fig.update_layout(
        title=dict(text=titre, x=0, font=dict(family="Fraunces, Georgia, serif", size=16, color=C["olive_fonce"])),
        font=dict(family="Nunito Sans, system-ui, sans-serif", size=12, color=C["texte"]),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        height=HAUTEUR_GRAPHIQUE, margin=dict(l=4, r=12, t=44, b=8), showlegend=False,
    )
    return fig


def _afficher_plotly(fig, cle: str) -> None:
    config = {"displayModeBar": False}
    try:
        st.plotly_chart(fig, width="stretch", config=config, key=cle)
    except TypeError:  # Streamlit plus ancien
        st.plotly_chart(fig, use_container_width=True, config=config, key=cle)


def _graphique_utilisation(huileries: pd.DataFrame):
    import plotly.graph_objects as go

    d = huileries.sort_values("taux_utilisation_pct")
    couleurs = [C["or"] if t >= SEUIL_TENSION_PCT else C["olive"] for t in d["taux_utilisation_pct"]]
    fig = go.Figure(go.Bar(
        x=d["taux_utilisation_pct"], y=d["ville"], orientation="h", marker_color=couleurs,
        text=[f"{fmt_decimal(t, 1)} %" for t in d["taux_utilisation_pct"]], textposition="outside", cliponaxis=False,
        customdata=list(zip(d["olives_recues_t"], d["capacite_saison_t"])),
        hovertemplate="<b>%{y}</b><br>%{x:.1f} % de la capacité<br>%{customdata[0]:,.0f} t reçues sur %{customdata[1]:,.0f} t<extra></extra>",
    ))
    fig.add_vline(x=100, line_dash="dot", line_color=C["rouge"], line_width=1)
    fig.update_xaxes(range=[0, 118], ticksuffix=" %", gridcolor=C["bord"], zeroline=False)
    fig.update_yaxes(automargin=True)
    return _mise_en_forme(fig, "Utilisation de la capacité sur la saison")


def _graphique_couts(cout_fixe: float, cout_transport: float):
    import plotly.graph_objects as go

    fig = go.Figure(go.Pie(
        labels=["Coûts fixes d'ouverture", "Transport des olives"], values=[cout_fixe, cout_transport], hole=0.62,
        marker=dict(colors=[C["olive"], C["or"]], line=dict(color="#FFFFFF", width=2)),
        sort=False, textinfo="percent", textfont=dict(color="#FFFFFF", size=13),
        hovertemplate="%{label}<br>%{value:,.0f} DT (%{percent})<extra></extra>",
    ))
    total = cout_fixe + cout_transport
    fig.add_annotation(text=f"<b>{fmt_nombre(total)}</b><br><span style='font-size:11px'>DT au total</span>",
                       showarrow=False, font=dict(size=15, color=C["olive_fonce"]))
    fig = _mise_en_forme(fig, "Répartition du coût total")
    fig.update_layout(showlegend=True, legend=dict(orientation="v", x=0.74, y=0.5, font=dict(size=12)),
                      margin=dict(l=4, r=4, t=44, b=8))
    return fig


# --------------------------------------------------------------------------- #
# Page
# --------------------------------------------------------------------------- #
metrics = entete_page("M1 – Localisation des huileries", membre=1, module="M1")
params_session = lire_parametres_session()

section("Paramètres", "Choisissez le budget d'ouverture, puis relancez le module.")
with panneau(cle="m1"):
    col_curseur, col_bouton = st.columns([4, 1], vertical_alignment="bottom")
    with col_curseur:
        defaut = int(round(float(params_session.get("budget_ouverture_dt", 800_000)) / BUDGET_PAS) * BUDGET_PAS)
        defaut = min(max(defaut, BUDGET_MIN), BUDGET_MAX)
        budget = st.slider("Budget d'ouverture (DT)", BUDGET_MIN, BUDGET_MAX, defaut, BUDGET_PAS, key="m1_budget")
    with col_bouton:
        # on complète les paramètres globaux : run() ne relit parametres.json que si params est vide
        bouton_resoudre(run, {**params_session, "budget_ouverture_dt": budget}, cle="m1", libelle="Résoudre M1")

section("Résultats", "Dernier calcul du scénario en cours.")
kpis_indicateurs(metrics, {
    "nb_huileries_ouvertes": "Huileries ouvertes",
    "cout_fixe_dt": "Coûts fixes (DT)",
    "cout_transport_dt": "Transport des olives (DT)",
})

huileries_brut = lire_sortie(DOSSIER, "huileries_ouvertes.csv")
affectation_brut = lire_sortie(DOSSIER, "affectation_zones.csv")
infaisable = bool(metrics) and metrics.get("statut") == "infaisable"
sans_resultat = (huileries_brut is None or huileries_brut.empty or affectation_brut is None or affectation_brut.empty)

if infaisable or sans_resultat:
    vide("Aucune huilerie n'a pu être ouverte avec ce budget : augmentez-le (ou la distance maximale) puis relancez M1."
         if infaisable else "Pas encore de résultat pour ce scénario. Lancez M1 pour afficher la carte et les graphiques.")
else:
    zones = lire_donnee_session("zones.csv")
    sites = lire_donnee_session("sites_candidats.csv")
    huileries, affectation = _enrichir(huileries_brut, affectation_brut, zones, sites, params_session)

    indicateurs = (metrics or {}).get("indicateurs") or {}
    cout_fixe = float(indicateurs.get("cout_fixe_dt", huileries["cout_fixe_dt"].sum()))
    cout_transport = float(indicateurs.get("cout_transport_dt", affectation["cout_transport_dt"].sum()))

    gauche, droite = st.columns(2, gap="large")
    with gauche:
        afficher_carte(_construire_carte(zones, sites, huileries, affectation), hauteur=HAUTEUR_CARTE)
    with droite:
        _afficher_plotly(_graphique_utilisation(huileries), "m1_utilisation")
        _afficher_plotly(_graphique_couts(cout_fixe, cout_transport), "m1_couts")

    total = cout_fixe + cout_transport
    plus_charge = huileries.loc[huileries["taux_utilisation_pct"].idxmax()]
    if total > 0:
        a_savoir(
            f"Les coûts fixes pèsent {fmt_decimal(100 * cout_fixe / total, 0)} % du coût total ; "
            f"{plus_charge['ville']} est l'huilerie la plus sollicitée, à {fmt_decimal(plus_charge['taux_utilisation_pct'], 0)} % de sa capacité.",
            titre="À retenir")

    section("Détail", "Tableaux téléchargeables.")
    onglet_hui, onglet_aff = st.tabs(["Huileries ouvertes", "Affectation des zones"])
    with onglet_hui:
        huileries_aff = huileries[[
            "id_site", "ville", "capacite_t_jour", "capacite_saison_t",
            "olives_recues_t", "taux_utilisation_pct", "cout_fixe_dt",
        ]].rename(columns={
            "id_site": "Code",
            "ville": "Huilerie",
            "capacite_t_jour": "Capacité (t/j)",
            "capacite_saison_t": "Capacité saison (t)",
            "olives_recues_t": "Olives reçues (t)",
            "taux_utilisation_pct": "Utilisation (%)",
            "cout_fixe_dt": "Coût fixe (DT)",
        })
        afficher_tableau(huileries_aff, formats={
            "Capacité (t/j)": "%.0f", "Capacité saison (t)": "%.0f",
            "Olives reçues (t)": "%.0f", "Utilisation (%)": "%.1f", "Coût fixe (DT)": "%.0f"}, hauteur=178)
        telecharger_csv(huileries_brut, "huileries_ouvertes.csv", cle="m1-huileries")
    with onglet_aff:
        affectation_aff = affectation.rename(columns={
            "id_zone": "Code zone",
            "nom_zone": "Zone de récolte",
            "id_site": "Code site",
            "ville": "Huilerie",
            "apport_t": "Apport (t)",
            "distance_km": "Distance (km)",
            "cout_transport_dt": "Coût transport (DT)",
        })
        afficher_tableau(affectation_aff, formats={
            "Apport (t)": "%.0f", "Distance (km)": "%.1f", "Coût transport (DT)": "%.0f"}, hauteur=460)
        telecharger_csv(affectation_brut, "affectation_zones.csv", cle="m1-affectation")

pied_page()