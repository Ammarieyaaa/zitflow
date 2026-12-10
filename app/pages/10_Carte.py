"""Page Carte (tâche 8, membre 8) : toutes les couches géographiques de ZitFlow.

Couches (menu LayerControl) :
  zones (cercles ∝ olives) · huileries (vert = ouverte, gris = fermée) ·
  flux de collecte (épaisseur ∝ tonnes) · ports · chemins d'export (M8) ·
  tournées (M9, une couleur par camion).

Lecture des données : outputs/<scénario>/<fichier>.csv, sinon mocks/<fichier>.csv.
Les données de base (zones, sites, ports, nœuds, clients) viennent de data/.
Les sorties et mocks sont lus dans leurs sous-dossiers de module (convention common/io.py).
"""
from __future__ import annotations

import re
from pathlib import Path

import folium
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

try:
    st.set_page_config(page_title="Carte · ZitFlow", page_icon="🗺️", layout="wide")
except Exception:  # déjà appelé par app.py
    pass

# --------------------------------------------------------------------------- #
# Chemins : app/pages/10_Carte.py  ->  racine du dépôt = parents[2]
# --------------------------------------------------------------------------- #
ROOT = Path(__file__).resolve().parents[2]
DATA, MOCKS, OUTPUTS = ROOT / "data", ROOT / "mocks", ROOT / "outputs"

CENTRE = (35.5, 10.2)
COULEURS_CAMIONS = ["#e6194b", "#3cb44b", "#4363d8", "#f58231", "#911eb4", "#46f0f0"]
COULEURS_MARCHES = {"IT": "#2e7d32", "ES": "#ef6c00", "FR": "#1565c0",
                    "US": "#6a1b9a", "CN": "#c62828"}


# --------------------------------------------------------------------------- #
# Lecture des fichiers
# --------------------------------------------------------------------------- #
# Les fichiers de sortie sont rangés par module, conformément à common/io.py.
DOSSIERS_MODULES = {
    "huileries_ouvertes.csv": "m1_localisation",
    "collecte.csv": "m2_collecte",
    "routes_export.csv": "m8_ports",
    "tournees.csv": "m9_tournees",
    "ventes.csv": "m7_marches",
}


def lire(nom: str, scenario: str | None = None):
    """Lit outputs/<scénario>/<module>/ puis mocks/<module>/ (contrat ZitFlow)."""
    module = DOSSIERS_MODULES.get(nom)
    if module is None:
        return None, None

    candidats = []
    if scenario:
        candidats.append((OUTPUTS / scenario / module / nom, f"outputs/{scenario}/{module}"))
        # Compatibilité avec d'anciens exports éventuellement placés à plat.
        candidats.append((OUTPUTS / scenario / nom, f"outputs/{scenario}"))
    candidats.append((MOCKS / module / nom, f"mocks/{module}"))

    for chemin, origine in candidats:
        if chemin.exists():
            try:
                df = pd.read_csv(chemin, encoding="utf-8")
                if len(df):
                    return df, origine
            except (OSError, pd.errors.ParserError, UnicodeDecodeError):
                continue
    return None, None


@st.cache_data(show_spinner=False)
def lire_data(nom: str):
    chemin = DATA / nom
    return pd.read_csv(chemin) if chemin.exists() else None


def colonne(df: pd.DataFrame, *noms: str):
    for n in noms:
        if n in df.columns:
            return n
    return None


def scenarios_disponibles() -> list[str]:
    if not OUTPUTS.exists():
        return []
    dossiers = sorted(d.name for d in OUTPUTS.iterdir()
                      if d.is_dir() and any(d.rglob("*.csv")))
    return dossiers


# --------------------------------------------------------------------------- #
# Résolution nom/identifiant -> (lat, lon)
# --------------------------------------------------------------------------- #
def construire_resolveur(*frames: pd.DataFrame | None) -> dict[str, tuple[float, float]]:
    table: dict[str, tuple[float, float]] = {}
    for df in frames:
        if df is None or "lat" not in df.columns or "lon" not in df.columns:
            continue
        for _, ligne in df.iterrows():
            try:
                pos = (float(ligne["lat"]), float(ligne["lon"]))
            except (TypeError, ValueError):
                continue
            for c in df.columns:
                if c in ("lat", "lon"):
                    continue
                v = ligne[c]
                if isinstance(v, str) and v.strip():
                    table.setdefault(v.strip().lower(), pos)
    return table


def position(resolveur, cle) -> tuple[float, float] | None:
    return resolveur.get(str(cle).strip().lower())


def analyser_chemin(chemin: str, resolveur) -> list[tuple[float, float]]:
    """'Sousse > Enfidha > Radès' (séparateurs ->, →, >, ;, |, ,) -> liste de points."""
    etapes = [e for e in re.split(r"\s*(?:->|→|>|;|\||,)\s*", str(chemin)) if e.strip()]
    points = [position(resolveur, e) for e in etapes]
    return [p for p in points if p]


def hhmm(minutes_depuis_6h) -> str:
    try:
        total = int(minutes_depuis_6h) + 6 * 60
        return f"{total // 60:02d}h{total % 60:02d}"
    except (TypeError, ValueError):
        return "?"


# --------------------------------------------------------------------------- #
# Barre latérale
# --------------------------------------------------------------------------- #
st.title("🗺️ Carte de la chaîne ZitFlow")

dispo = scenarios_disponibles()
with st.sidebar:
    st.header("Affichage")
    if dispo:
        defaut = dispo.index("reference") if "reference" in dispo else 0
        scenario = st.selectbox("Scénario", dispo, index=defaut)
    else:
        scenario = None
        st.info("Aucune sortie dans outputs/ : affichage avec les mocks.")
    semaine = st.select_slider("Semaine", options=["Toutes", 1, 2, 3, 4, 5, 6], value="Toutes")
    st.caption("Utilisez le menu en haut à droite de la carte pour afficher ou cacher chaque couche.")

# --------------------------------------------------------------------------- #
# Chargement
# --------------------------------------------------------------------------- #
zones = lire_data("zones.csv")
sites = lire_data("sites_candidats.csv")
ports = lire_data("ports.csv")
noeuds = lire_data("noeuds.csv")
clients = lire_data("clients.csv")

ouvertes, orig_ouv = lire("huileries_ouvertes.csv", scenario)
collecte, orig_col = lire("collecte.csv", scenario)
routes, orig_rou = lire("routes_export.csv", scenario)
tournees, orig_tou = lire("tournees.csv", scenario)

if zones is None or sites is None:
    st.error("Fichiers data/zones.csv et data/sites_candidats.csv introuvables. "
             "Lancez d'abord : python data/make_data.py")
    st.stop()

resolveur = construire_resolveur(sites, zones, ports, noeuds, clients)


def filtrer_semaine(df: pd.DataFrame | None) -> pd.DataFrame | None:
    if df is None or semaine == "Toutes" or "semaine" not in df.columns:
        return df
    return df[df["semaine"] == semaine]


# --------------------------------------------------------------------------- #
# Carte
# --------------------------------------------------------------------------- #
m = folium.Map(location=CENTRE, zoom_start=7, tiles="OpenStreetMap", control_scale=True)

# 1) Zones de production : cercles proportionnels aux olives
g_zones = folium.FeatureGroup(name="🫒 Zones (olives)", show=True)
col_apport = colonne(zones, "apport_t", "prevision_olives_t")
max_apport = float(zones[col_apport].max()) if col_apport else 1.0
for _, z in zones.iterrows():
    apport = float(z[col_apport]) if col_apport else 0.0
    rayon = 6 + 24 * (apport / max_apport) ** 0.5
    folium.CircleMarker(
        location=(z["lat"], z["lon"]),
        radius=rayon,
        color="#6b8e23", weight=1, fill=True, fill_color="#9acd32", fill_opacity=0.45,
        tooltip=f"{z.get('nom', z['id_zone'])} ({z['id_zone']})",
        popup=folium.Popup(f"<b>{z.get('nom', '')}</b><br>Apport : {apport:,.0f} t d'olives", max_width=250),
    ).add_to(g_zones)
g_zones.add_to(m)

# 2) Huileries : vert = ouverte, gris = fermée
ids_ouverts = set(ouvertes["id_site"]) if ouvertes is not None and "id_site" in ouvertes.columns else set()
g_site = folium.FeatureGroup(name="🏭 Huileries", show=True)
for _, s in sites.iterrows():
    ouverte = s["id_site"] in ids_ouverts
    html = (f"<b>{s['ville']} ({s['id_site']})</b><br>"
            f"{'Ouverte' if ouverte else 'Fermée'}<br>"
            f"Capacité : {s['capacite_t_jour']} t/jour · {s['nb_lignes']} lignes<br>"
            f"Coût fixe : {s['cout_fixe_dt']:,.0f} DT")
    folium.Marker(
        location=(s["lat"], s["lon"]),
        icon=folium.Icon(color="green" if ouverte else "gray", icon="industry", prefix="fa"),
        tooltip=f"{s['ville']} – {'ouverte' if ouverte else 'fermée'}",
        popup=folium.Popup(html, max_width=280),
    ).add_to(g_site)
g_site.add_to(m)

# 3) Flux de collecte : épaisseur selon les tonnes
g_flux = folium.FeatureGroup(name="🚛 Flux de collecte (M2)", show=True)
col = filtrer_semaine(collecte)
if col is not None and {"id_zone", "id_site", "olives_t"} <= set(col.columns):
    flux = col.groupby(["id_zone", "id_site"], as_index=False)["olives_t"].sum()
    tmax = max(float(flux["olives_t"].max()), 1.0)
    pos_site = {r["id_site"]: (r["lat"], r["lon"]) for _, r in sites.iterrows()}
    pos_zone = {r["id_zone"]: (r["lat"], r["lon"]) for _, r in zones.iterrows()}
    for _, f in flux.iterrows():
        a, b = pos_zone.get(f["id_zone"]), pos_site.get(f["id_site"])
        if a and b and f["olives_t"] > 0:
            folium.PolyLine(
                [a, b], color="#8d6e63", opacity=0.8,
                weight=1.5 + 9 * f["olives_t"] / tmax,
                tooltip=f"{f['id_zone']} → {f['id_site']} : {f['olives_t']:,.0f} t",
            ).add_to(g_flux)
g_flux.add_to(m)

# 4) Ports
g_ports = folium.FeatureGroup(name="⚓ Ports", show=True)
if ports is not None:
    c_nom = colonne(ports, "nom", "ville", "port")
    for _, p in ports.iterrows():
        nom = p[c_nom] if c_nom else p.get("id_port", "")
        folium.Marker(
            location=(p["lat"], p["lon"]),
            icon=folium.Icon(color="blue", icon="anchor", prefix="fa"),
            tooltip=f"Port de {nom}",
            popup=folium.Popup(f"<b>Port {nom}</b> ({p.get('id_port', '')})", max_width=220),
        ).add_to(g_ports)
g_ports.add_to(m)

# 5) Chemins d'export (M8)
g_exp = folium.FeatureGroup(name="🚢 Chemins d'export (M8)", show=True)
rou = filtrer_semaine(routes)
ventes, _ = lire("ventes.csv", scenario)
vol = {}
if ventes is not None and {"id_marche", "semaine", "volume_t"} <= set(ventes.columns):
    vol = ventes.groupby(["id_marche", "semaine"])["volume_t"].sum().to_dict()
if rou is not None and "chemin" in rou.columns:
    for _, r in rou.iterrows():
        pts = analyser_chemin(r["chemin"], resolveur)
        if len(pts) < 2 and "id_port" in rou.columns:
            usine = position(resolveur, "sousse")
            port = position(resolveur, r["id_port"])
            pts = [p for p in (usine, port) if p]
        if len(pts) >= 2:
            marche = str(r.get("id_marche", ""))
            v = vol.get((r.get("id_marche"), r.get("semaine")), 0.0)
            folium.PolyLine(
                pts, color=COULEURS_MARCHES.get(marche, "#455a64"),
                weight=3 + min(v / 20, 8), opacity=0.8,
                dash_array="8 6",
                tooltip=(f"{marche} via {r.get('id_port', '?')} · "
                         f"{v:,.0f} t · {r.get('distance_km', 0):,.0f} km · {r.get('cout_dt', 0):,.0f} DT"),
            ).add_to(g_exp)
g_exp.add_to(m)

# 6) Tournées de livraison (M9) : une couleur par camion
g_tour = folium.FeatureGroup(name="📦 Tournées (M9)", show=True)
tou = filtrer_semaine(tournees)
if clients is not None:
    for _, c in clients.iterrows():
        folium.CircleMarker(
            location=(c["lat"], c["lon"]), radius=4, color="#37474f",
            fill=True, fill_opacity=0.9, tooltip=f"Client {c['nom']}",
        ).add_to(g_tour)
if tou is not None and {"id_camion", "ordre", "de", "vers"} <= set(tou.columns):
    camions = sorted(tou["id_camion"].unique())
    couleur = {k: COULEURS_CAMIONS[i % len(COULEURS_CAMIONS)] for i, k in enumerate(camions)}
    resolveur_t = dict(resolveur)
    for alias in ("depot", "dépôt", "usine", "0"):
        resolveur_t.setdefault(alias, resolveur.get("sousse"))
    for _, t in tou.sort_values(["id_camion", "ordre"]).iterrows():
        a, b = position(resolveur_t, t["de"]), position(resolveur_t, t["vers"])
        if a and b:
            folium.PolyLine(
                [a, b], color=couleur[t["id_camion"]], weight=4, opacity=0.9,
                tooltip=(f"Camion {t['id_camion']} · {t['de']} → {t['vers']} · "
                         f"arrivée {hhmm(t.get('arrivee_min'))} · charge {t.get('charge_t', 0)} t"),
            ).add_to(g_tour)
g_tour.add_to(m)

folium.LayerControl(collapsed=False).add_to(m)

# --------------------------------------------------------------------------- #
# Affichage Streamlit
# --------------------------------------------------------------------------- #
k1, k2, k3, k4 = st.columns(4)
k1.metric("Huileries ouvertes", f"{len(ids_ouverts)} / {len(sites)}")
k2.metric("Olives collectées (t)", f"{col['olives_t'].sum():,.0f}" if col is not None and "olives_t" in col.columns else "—")
k3.metric("Export : routes tracées", len(rou) if rou is not None else 0)
k4.metric("Tournées : segments", len(tou) if tou is not None else 0)

st_folium(m, use_container_width=True, height=650, returned_objects=[])

sources = {"huileries": orig_ouv, "collecte": orig_col, "export": orig_rou, "tournées": orig_tou}
st.caption("Sources des couches : " + " · ".join(f"{k} = {v or 'absent'}" for k, v in sources.items())
           + f" · Scénario : {scenario or 'mocks'} · Semaine : {semaine}")
manquants = [k for k, v in sources.items() if v is None]
if manquants:
    st.warning("Couches sans données (ni sortie, ni mock) : " + ", ".join(manquants))