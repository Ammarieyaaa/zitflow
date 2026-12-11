"""ZitFlow - Page M8 : Ports et chemins d'export (PLNE).

Aide à la décision : coût du transport routier et capacité des ports -> port retenu et chemin depuis l'usine
pour chaque pays d'export, semaine par semaine.
Lit outputs/<scénario>/m8_ports/ (mocks/ en secours) et les volumes de M7 ; le bouton relance M8 avec les paramètres choisis.
Mise en page : paramètres, indicateurs, carte Folium (chemin vers chaque port, épaisseur selon le volume) + charge des ports,
tableau du coût par marché, détail des routes.
"""
from __future__ import annotations

import html as _html
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from app.page_modele import (  # noqa: E402
    C, PALETTE_GRAPHIQUES, a_savoir, afficher_carte, afficher_tableau, bouton_resoudre, encart,
    entete_page, fiche, fmt_decimal, fmt_dt, fmt_nombre, lire_donnee_session, lire_parametres_session, lire_sortie,
    panneau, pied_page, section, telecharger_csv, vide,
)
from modules.m8_ports.optimizer import run  # noqa: E402

DOSSIER = "m8_ports"
MARCHE_LOCAL = "TN"          # la Tunisie est livrée par M9, pas par M8
HAUTEUR_CARTE = 520
EPAISSEUR_MIN, EPAISSEUR_MAX = 3, 16   # épaisseur (px) d'un trait de la carte, selon le volume qui y passe
SEUIL_PORT_CHARGE = 0.95     # au-delà de 95 % de la capacité, on signale un port presque plein


# --------------------------------------------------------------------------- #
# Aides de données
# --------------------------------------------------------------------------- #
def _volumes_export() -> pd.DataFrame:
    """Volumes exportés par marché et par semaine (V_kt), lus dans ventes.csv de M7 (hors Tunisie)."""
    ventes = lire_sortie("m7_marches", "ventes.csv")
    if ventes is None or ventes.empty:
        return pd.DataFrame(columns=["id_marche", "semaine", "volume_t"])
    ventes = ventes[ventes["id_marche"] != MARCHE_LOCAL]
    return ventes.groupby(["id_marche", "semaine"], as_index=False)["volume_t"].sum()


def _couleurs_ports(ports: pd.DataFrame) -> dict[str, str]:
    return {p: PALETTE_GRAPHIQUES[i % len(PALETTE_GRAPHIQUES)] for i, p in enumerate(ports["id_port"])}


def _charge_ports(routes: pd.DataFrame) -> pd.DataFrame:
    """Tonnes envoyées à chaque port chaque semaine (routes enrichies du volume)."""
    return routes.groupby(["id_port", "semaine"], as_index=False)["volume_t"].sum()


def _couleur_taux(taux: float) -> str:
    """Vert tant qu'il reste de la marge, or près de la saturation, rouge si la capacité est atteinte."""
    if taux >= 1.0 - 1e-9:
        return C["rouge"]
    return C["or"] if taux >= SEUIL_PORT_CHARGE else C["vert"]


# --------------------------------------------------------------------------- #
# Carte Folium : un trait par tronçon de route, épaisseur selon le volume qui y passe
# --------------------------------------------------------------------------- #
def _troncons(sem: pd.DataFrame) -> dict[tuple[str, str, str], dict]:
    """Regroupe les routes de la semaine par tronçon (de, vers, port) : volume cumulé et marchés qui l'empruntent.

    Plusieurs marchés partagent souvent le même tronçon (ex. Sousse > Enfidha) : on additionne leurs volumes
    pour que la carte montre la charge réelle de la route.
    """
    out: dict[tuple[str, str, str], dict] = {}
    for r in sem.itertuples():
        etapes = str(r.chemin).split(">")
        for a, b in zip(etapes[:-1], etapes[1:]):
            t = out.setdefault((a, b, r.id_port), {"volume": 0.0, "marches": []})
            t["volume"] += float(r.volume_t)
            t["marches"].append(r.nom_marche)
    return out


def _legende_html(couleurs: dict[str, str], noms: dict[str, str]) -> str:
    lignes = "".join(
        f'<div style="margin:3px 0;white-space:nowrap"><span style="display:inline-block;width:18px;height:0;'
        f'border-top:4px solid {c};margin-right:8px;vertical-align:middle"></span>Vers {_html.escape(noms[p])}</div>'
        for p, c in couleurs.items())
    taux = "".join(
        f'<span style="display:inline-block;width:10px;height:10px;border-radius:50%;background:{c};margin:0 4px 0 0;'
        f'vertical-align:middle"></span>{lib}&nbsp;&nbsp;'
        for c, lib in ((C["vert"], "marge"), (C["or"], "presque plein"), (C["rouge"], "plein")))
    return ('<div style="position:fixed;bottom:22px;left:12px;z-index:9999;background:rgba(255,255,255,.94);'
            f'border:1px solid {C["bord"]};border-radius:8px;padding:8px 12px 6px 10px;'
            f'font:600 12px \'Nunito Sans\',system-ui,sans-serif;color:{C["texte"]};box-shadow:0 1px 4px rgba(0,0,0,.15)">'
            f'{lignes}<div style="margin:5px 0 3px 0;white-space:nowrap">Épaisseur du trait = tonnes transportées</div>'
            f'<div style="margin:3px 0;white-space:nowrap"><span style="display:inline-block;width:12px;height:12px;'
            f'border-radius:50%;background:{C["olive_fonce"]};margin:0 8px 0 3px;vertical-align:middle"></span>Usine</div>'
            f'<div style="margin:3px 0;white-space:nowrap;font-weight:400">Port : {taux}</div></div>')


def _construire_carte(sem: pd.DataFrame, charge: dict[str, float], ports: pd.DataFrame, noeuds: pd.DataFrame,
                      capacites: dict[str, float], couleurs: dict[str, str], usine_ville: str):
    import folium

    esc = _html.escape
    coord = {r.nom: (float(r.lat), float(r.lon)) for r in noeuds.itertuples()}
    noms_ports = dict(zip(ports["id_port"], ports["nom"]))
    carte = folium.Map(location=[35.5, 10.2], zoom_start=8, tiles="OpenStreetMap", control_scale=True)

    # Tronçons empruntés : épaisseur proportionnelle au volume qui y passe
    troncons = _troncons(sem)
    vmax = max((t["volume"] for t in troncons.values()), default=1.0) or 1.0
    for (a, b, p), t in sorted(troncons.items(), key=lambda kv: kv[1]["volume"]):   # les plus gros dessinés en dernier
        if a not in coord or b not in coord:
            continue
        epaisseur = EPAISSEUR_MIN + (EPAISSEUR_MAX - EPAISSEUR_MIN) * t["volume"] / vmax
        folium.PolyLine(
            [coord[a], coord[b]], color=couleurs[p], weight=epaisseur, opacity=0.85,
            tooltip=f"{esc(a)} → {esc(b)} · {fmt_decimal(t['volume'], 1)} t · {esc(', '.join(sorted(t['marches'])))}",
        ).add_to(carte)

    # Usine (point de départ de tous les chemins)
    if usine_ville in coord:
        folium.CircleMarker(
            list(coord[usine_ville]), radius=13, color="#FFFFFF", weight=2, fill=True, fill_color=C["olive_fonce"],
            fill_opacity=1, tooltip=f"Usine · {esc(usine_ville)}",
        ).add_to(carte)

    # Ports : couleur selon le remplissage, étiquette « charge / capacité »
    for r in ports.itertuples():
        cap, tonnes = float(capacites[r.id_port]), float(charge.get(r.id_port, 0.0))
        taux = tonnes / cap if cap else 0.0
        servis = sem[sem["id_port"] == r.id_port]
        liste = "<br>".join(f"{esc(str(x.nom_marche))} : {fmt_decimal(x.volume_t, 1)} t" for x in servis.itertuples()) or "aucun"
        detail = (f"<b>Port de {esc(str(r.nom))}</b> ({esc(str(r.id_port))})<br>Charge : {fmt_decimal(tonnes, 1)} t sur "
                  f"{fmt_decimal(cap, 0)} t ({fmt_decimal(100 * taux, 0)} %)<br>Frais de port : {fmt_decimal(r.frais_dt_t, 0)} DT/t"
                  f"<br><u>Marchés servis</u><br>{liste}")
        cote = "left" if float(r.lon) < 10.5 else "right"
        folium.CircleMarker(
            [float(r.lat), float(r.lon)], radius=9, color="#FFFFFF", weight=2, fill=True, fill_color=_couleur_taux(taux),
            fill_opacity=1, popup=folium.Popup(detail, max_width=260),
            tooltip=folium.Tooltip(f"{esc(str(r.nom))} · {fmt_decimal(tonnes, 0)} / {fmt_decimal(cap, 0)} t", permanent=True,
                                   direction=cote, offset=(-12 if cote == "left" else 12, 0)),
        ).add_to(carte)

    carte.get_root().html.add_child(folium.Element(_legende_html(couleurs, noms_ports)))
    points = [coord[n] for (a, b, _p) in troncons for n in (a, b) if n in coord]
    points += [(float(r.lat), float(r.lon)) for r in ports.itertuples()]
    carte.fit_bounds([[min(p[0] for p in points), min(p[1] for p in points)],
                      [max(p[0] for p in points), max(p[1] for p in points)]], padding=(30, 30))
    return carte


# --------------------------------------------------------------------------- #
# Graphique Plotly : charge des ports semaine par semaine face à leur capacité
# --------------------------------------------------------------------------- #
def _afficher_plotly(fig, cle: str) -> None:
    config = {"displayModeBar": False}
    try:
        st.plotly_chart(fig, width="stretch", config=config, key=cle)
    except TypeError:  # Streamlit plus ancien
        st.plotly_chart(fig, use_container_width=True, config=config, key=cle)


def _graphique_charge(charge: pd.DataFrame, ports: pd.DataFrame, capacites: dict[str, float], couleurs: dict[str, str]):
    import plotly.graph_objects as go

    fig = go.Figure()
    semaines = sorted(charge["semaine"].unique())
    for r in ports.itertuples():
        # Une barre par semaine, 0 t si le port n'est pas utilisé (il apparaît quand même dans la légende)
        d = (charge[charge["id_port"] == r.id_port].set_index("semaine")["volume_t"]
             .reindex(semaines, fill_value=0.0).rename("volume_t").rename_axis("semaine").reset_index())
        fig.add_trace(go.Bar(
            x=[f"S{int(s)}" for s in d["semaine"]], y=d["volume_t"], name=str(r.nom), marker_color=couleurs[r.id_port],
            hovertemplate=f"<b>{_html.escape(str(r.nom))}</b> · %{{x}}<br>%{{y:.1f}} t<extra></extra>"))
        fig.add_hline(y=float(capacites[r.id_port]), line_dash="dot", line_color=couleurs[r.id_port], line_width=1)
    fig.update_layout(
        title=dict(text="Charge des ports (trait pointillé = capacité)", x=0,
                   font=dict(family="Fraunces, Georgia, serif", size=16, color=C["olive_fonce"])),
        font=dict(family="Nunito Sans, system-ui, sans-serif", size=12, color=C["texte"]),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", barmode="group", height=330,
        margin=dict(l=4, r=12, t=44, b=8), legend=dict(orientation="h", y=-0.15), yaxis_title="Tonnes par semaine")
    fig.update_yaxes(gridcolor=C["bord"], zeroline=False)
    return fig


# --------------------------------------------------------------------------- #
# Page
# --------------------------------------------------------------------------- #
metrics = entete_page("M8 – Ports et chemins d'export", membre=8, module="M8")
base = dict(lire_parametres_session())
ports = lire_donnee_session("ports.csv")
noeuds = lire_donnee_session("noeuds.csv")
marches = lire_donnee_session("marches.csv")
noms_marches = dict(zip(marches["id_marche"], marches["nom"]))
noms_ports = dict(zip(ports["id_port"], ports["nom"]))
couleurs = _couleurs_ports(ports)

# Paramètres du dernier calcul (metrics.json) ; à défaut (mock), les valeurs de data/ : c'est avec eux qu'on affiche
# capacités et taux de remplissage, pour que les résultats restent cohérents avec le modèle qui les a produits.
_ind = (metrics or {}).get("indicateurs") or {}
init_cout = float(_ind.get("cout_tkm_huile", base["cout_tkm_huile"]))
init_cap = {p: float(_ind.get("capacite_ports_t_sem", {}).get(p, c))
            for p, c in zip(ports["id_port"], ports["capacite_t_sem"])}

section("Paramètres", "Choisissez le coût de transport et la capacité de chaque port, puis relancez le module.")
with panneau(cle="m8"):
    colonnes = st.columns([2] + [2] * len(ports) + [2.3], vertical_alignment="bottom")
    with colonnes[0]:
        cout_tkm = st.number_input("Transport routier (DT/t·km)", min_value=0.0, value=init_cout, step=0.01,
                                   format="%.3f", key="m8_cout_tkm")
    cap_saisies: dict[str, float] = {}
    for col, r in zip(colonnes[1:-1], ports.itertuples()):
        with col:
            cap_saisies[r.id_port] = st.number_input(f"Capacité {r.nom} (t/sem)", min_value=0.0, value=init_cap[r.id_port],
                                                     step=10.0, format="%.0f", key=f"m8_cap_{r.id_port}")
    with colonnes[-1]:
        bouton_resoudre(run, {**base, "cout_tkm_huile": cout_tkm, "capacites_ports_t_sem": cap_saisies},
                        cle="m8", libelle="Résoudre M8")

if (cout_tkm, cap_saisies) != (init_cout, init_cap):
    encart("Les paramètres ont été modifiés. Les résultats affichés correspondent au dernier calcul : "
           "cliquez sur « Résoudre M8 » pour les actualiser.", "attention")

section("Résultats", "Dernier calcul du scénario en cours, toutes semaines confondues.")
routes_brut = lire_sortie(DOSSIER, "routes_export.csv")
if (metrics or {}).get("statut") == "infaisable" or (routes_brut is not None and routes_brut.empty):
    encart("Le modèle est infaisable : à une semaine donnée, les volumes à exporter dépassent ce que les ports peuvent "
           "accueillir (un marché ne se coupe pas entre deux ports).", "erreur")
    vide("Aucune route n'a pu être calculée : augmentez la capacité d'un port, puis relancez M8.")
    pied_page()
    st.stop()
if routes_brut is None:
    vide("Pas encore de résultat pour ce scénario. Lancez M8 pour afficher la carte et les coûts.")
    pied_page()
    st.stop()

# ---- Routes enrichies : volume de chaque marché (M7), noms lisibles ----
volumes = _volumes_export()
routes = routes_brut.merge(volumes, on=["id_marche", "semaine"], how="left")
routes["volume_t"] = routes["volume_t"].fillna(0.0)
routes["nom_marche"] = routes["id_marche"].map(noms_marches).fillna(routes["id_marche"])
routes["nom_port"] = routes["id_port"].map(noms_ports).fillna(routes["id_port"])
charge = _charge_ports(routes)
taux = charge.assign(cap=charge["id_port"].map(init_cap))
taux["taux"] = taux["volume_t"] / taux["cap"]
plus_charge = taux.loc[taux["taux"].idxmax()]

# ---- Indicateurs globaux ----
vol_total, cout_total = float(routes["volume_t"].sum()), float(routes["cout_dt"].sum())
km_moyen = float((routes["distance_km"] * routes["volume_t"]).sum() / vol_total) if vol_total else 0.0
utilises = ", ".join(sorted(routes["nom_port"].unique()))
fiche([
    ("Coût total d'export", fmt_dt(cout_total)),
    ("Volume exporté", f"{fmt_decimal(vol_total, 1)} t"),
    ("Coût moyen par tonne", f"{fmt_decimal(cout_total / vol_total, 2)} DT/t" if vol_total else "n/d"),
    ("Distance moyenne jusqu'au port", f"{fmt_decimal(km_moyen, 1)} km"),
    ("Ports utilisés", _html.escape(utilises)),
    ("Port le plus chargé", f"{_html.escape(noms_ports[plus_charge['id_port']])} · {fmt_decimal(100 * plus_charge['taux'], 0)} % "
                            f"(semaine {int(plus_charge['semaine'])})"),
])

# ---- Carte d'une semaine + charge des ports ----
semaines = sorted(int(s) for s in routes["semaine"].unique())
semaine = st.selectbox("Semaine", semaines, format_func=lambda s: f"Semaine {s}", key="m8_semaine")
sem = routes[routes["semaine"] == semaine]
charge_sem = dict(zip(*[charge[charge["semaine"] == semaine][c] for c in ("id_port", "volume_t")]))
usine_ville = str(lire_donnee_session("sites_candidats.csv").set_index("id_site").at[base["usine"], "ville"])

fiche([
    ("Coût de la semaine", fmt_dt(sem["cout_dt"].sum())),
    ("Volume de la semaine", f"{fmt_decimal(sem['volume_t'].sum(), 1)} t"),
])

gauche, droite = st.columns([3, 2], gap="large")
with gauche:
    afficher_carte(_construire_carte(sem, charge_sem, ports, noeuds, init_cap, couleurs, usine_ville), hauteur=HAUTEUR_CARTE)
with droite:
    _afficher_plotly(_graphique_charge(charge, ports, init_cap, couleurs), "m8_charge")

if plus_charge["taux"] >= SEUIL_PORT_CHARGE:
    a_savoir(
        f"{noms_ports[plus_charge['id_port']]} atteint {fmt_decimal(100 * plus_charge['taux'], 0)} % de sa capacité en semaine "
        f"{int(plus_charge['semaine'])} ({fmt_decimal(plus_charge['volume_t'], 1)} t sur {fmt_decimal(plus_charge['cap'], 0)} t). "
        "Le volume d'un marché n'est jamais coupé entre deux ports : quand un marché ne tient plus en entier dans un port, "
        "le modèle l'envoie vers un autre, même un peu plus cher. Les traits de la carte sont droits entre deux villes ; "
        "les distances du modèle sont celles de arcs_routiers.csv.", titre="À retenir")
else:
    a_savoir("Aucun port n'approche de sa capacité : chaque marché passe par le port le moins cher. Les traits de la carte sont "
             "droits entre deux villes ; les distances du modèle sont celles de arcs_routiers.csv.", titre="À retenir")

# ---- Tableau du coût par marché ----
section("Coût par marché", "Toutes semaines confondues : port(s) retenu(s), distance et coût.")
par_marche = routes.groupby("id_marche").apply(
    lambda g: pd.Series({
        "Marché": g["nom_marche"].iloc[0],
        "Port(s) retenu(s)": ", ".join(sorted(g["nom_port"].unique())),
        "Volume (t)": g["volume_t"].sum(),
        "Distance moyenne (km)": (g["distance_km"] * g["volume_t"]).sum() / g["volume_t"].sum() if g["volume_t"].sum() else 0.0,
        "Coût total (DT)": g["cout_dt"].sum(),
        "Coût moyen (DT/t)": g["cout_dt"].sum() / g["volume_t"].sum() if g["volume_t"].sum() else 0.0,
    }), include_groups=False,
).reset_index(drop=True)
afficher_tableau(par_marche, formats={"Volume (t)": "%.1f", "Distance moyenne (km)": "%.1f", "Coût total (DT)": "%.0f",
                                      "Coût moyen (DT/t)": "%.2f"}, hauteur=38 + 35 * len(par_marche))
telecharger_csv(par_marche, "cout_par_marche.csv", cle="m8-marches")

# ---- Détail ----
section("Détail", "Tableaux téléchargeables.")
onglet_sem, onglet_tout = st.tabs([f"Routes de la semaine {semaine}", "Toutes les routes (routes_export.csv)"])
with onglet_sem:
    detail = sem[["nom_marche", "nom_port", "chemin", "distance_km", "volume_t", "cout_dt"]].rename(columns={
        "nom_marche": "Marché", "nom_port": "Port", "chemin": "Chemin", "distance_km": "Distance (km)",
        "volume_t": "Volume (t)", "cout_dt": "Coût (DT)"})
    afficher_tableau(detail, formats={"Distance (km)": "%.1f", "Volume (t)": "%.1f", "Coût (DT)": "%.0f"},
                     hauteur=38 + 35 * len(detail))
    telecharger_csv(detail, f"routes_semaine_{semaine}.csv", cle="m8-semaine")
with onglet_tout:
    afficher_tableau(routes_brut, formats={"distance_km": "%.1f", "cout_dt": "%.2f"}, hauteur=460)
    telecharger_csv(routes_brut, "routes_export.csv", cle="m8-routes")

pied_page()