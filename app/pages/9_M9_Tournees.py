"""ZitFlow - Page M9 : Tournées de livraison (PLNE).

Aide à la décision : combien de camions, quelle capacité et quel coût au km -> trajet de chaque camion
vers les clients tunisiens, avec l'heure d'arrivée comparée à la fenêtre de chaque client.
Lit outputs/<scénario>/m9_tournees/ (mocks/ en secours) ; le bouton relance M9 avec les paramètres choisis.
Mise en page : paramètres, indicateurs, carte Folium (gauche) + camions (droite), arrivées et fenêtres de temps, tableaux.
"""
from __future__ import annotations

import html as _html
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from app.page_modele import (  # noqa: E402
    C, PALETTE_GRAPHIQUES, a_savoir, afficher_carte, afficher_tableau, bouton_resoudre, encart, entete_page,
    fiche, fmt_decimal, fmt_dt, fmt_nombre, kpis_indicateurs, lire_donnee_session, lire_parametres_session,
    lire_sortie, panneau, pied_page, scenario_courant, section, telecharger_csv, vide,
)
from modules.m9_tournees.optimizer import run  # noqa: E402

DOSSIER = "m9_tournees"
HAUTEUR_CARTE = 520
HEURE_ORIGINE_MIN = 6 * 60  # les minutes de tournees.csv et de clients.csv sont comptées depuis 6h00 (partie C3)
COULEURS_CAMIONS = PALETTE_GRAPHIQUES[:6]


# --------------------------------------------------------------------------- #
# Aides de mise en forme
# --------------------------------------------------------------------------- #
def _heure(minutes: float) -> str:
    """Minutes depuis 6h00 -> « 8 h 05 »."""
    t = int(round(HEURE_ORIGINE_MIN + float(minutes)))
    return f"{t // 60} h {t % 60:02d}"


def _fenetre(debut: float, fin: float) -> str:
    return f"{_heure(debut)} – {_heure(fin)}"


def _couleurs(camions: list[int]) -> dict[int, str]:
    return {k: COULEURS_CAMIONS[i % len(COULEURS_CAMIONS)] for i, k in enumerate(sorted(camions))}


# --------------------------------------------------------------------------- #
# Données d'une semaine : trajets enrichis avec les clients
# --------------------------------------------------------------------------- #
def _livraisons(sem: pd.DataFrame, clients: pd.DataFrame, depot: str) -> pd.DataFrame:
    """Une ligne par client livré : camion, ordre, arrivée, fenêtre, marge avant fermeture, tonnes livrées."""
    liv = sem[sem["vers"] != depot].merge(
        clients[["id_client", "nom", "debut_min", "fin_min"]], left_on="vers", right_on="id_client", how="left")
    liv["marge_min"] = liv["fin_min"] - liv["arrivee_min"]
    return liv.sort_values(["id_camion", "ordre"]).reset_index(drop=True)


def _resume_camions(sem: pd.DataFrame, depot: str, cap_t: float, cout_km: float) -> pd.DataFrame:
    """Une ligne par camion : clients, charge, taux de remplissage, km, coût, heure de retour à l'usine."""
    lignes = []
    for k, g in sem.groupby("id_camion"):
        retour = g[g["vers"] == depot]["arrivee_min"]
        charge = float(g["charge_t"].sum())
        km = float(g["distance_km"].sum())
        lignes.append({
            "Camion": int(k), "Clients livrés": int((g["vers"] != depot).sum()), "Charge (t)": charge,
            "Remplissage (%)": 100.0 * charge / cap_t if cap_t else 0.0, "Distance (km)": km, "Coût (DT)": km * cout_km,
            "Retour à l'usine": _heure(retour.max()) if len(retour) else "n/d",
        })
    return pd.DataFrame(lignes)


# --------------------------------------------------------------------------- #
# Carte Folium : un calque par camion, trajets en ligne droite entre arrêts
# --------------------------------------------------------------------------- #
def _legende_html(couleurs: dict[int, str]) -> str:
    lignes = "".join(
        f'<div style="margin:3px 0;white-space:nowrap"><span style="display:inline-block;width:18px;height:0;'
        f'border-top:4px solid {c};margin-right:8px;vertical-align:middle"></span>Camion {k}</div>'
        for k, c in couleurs.items())
    return ('<div style="position:fixed;bottom:22px;left:12px;z-index:9999;background:rgba(255,255,255,.94);'
            f'border:1px solid {C["bord"]};border-radius:8px;padding:8px 12px 6px 10px;'
            f'font:600 12px \'Nunito Sans\',system-ui,sans-serif;color:{C["texte"]};box-shadow:0 1px 4px rgba(0,0,0,.15)">'
            f'{lignes}<div style="margin:3px 0;white-space:nowrap"><span style="display:inline-block;width:12px;height:12px;'
            f'border-radius:50%;background:{C["olive_fonce"]};margin:0 12px 0 3px;vertical-align:middle"></span>Usine</div></div>')


def _construire_carte(sem: pd.DataFrame, liv: pd.DataFrame, clients: pd.DataFrame, depot: str,
                      depot_nom: str, coord_depot: tuple[float, float], couleurs: dict[int, str]):
    import folium

    esc = _html.escape
    coord = {r.id_client: (r.lat, r.lon) for r in clients.itertuples()}
    coord[depot] = coord_depot
    carte = folium.Map(location=[35.5, 10.2], zoom_start=8, tiles="OpenStreetMap", control_scale=True)

    groupes = {k: folium.FeatureGroup(name=f"Camion {k}", show=True).add_to(carte) for k in couleurs}

    # Trajets (y compris le retour à l'usine), infobulle au survol
    for r in sem.itertuples():
        folium.PolyLine(
            [coord[r.de], coord[r.vers]], color=couleurs[int(r.id_camion)], weight=4, opacity=0.85,
            tooltip=f"Camion {int(r.id_camion)} · {esc(str(r.de))} → {esc(str(r.vers))} · {fmt_decimal(r.distance_km, 1)} km",
        ).add_to(groupes[int(r.id_camion)])

    # Usine
    folium.CircleMarker(
        list(coord_depot), radius=12, color="#FFFFFF", weight=2, fill=True, fill_color=C["olive_fonce"], fill_opacity=1,
        tooltip=f"Usine · {esc(depot_nom)}",
    ).add_to(carte)

    # Clients : pastille numérotée (ordre de passage) de la couleur du camion
    for r in liv.itertuples():
        k = int(r.id_camion)
        pastille = (f'<div style="background:{couleurs[k]};color:#fff;border:2px solid #fff;border-radius:50%;width:24px;'
                    f'height:24px;line-height:20px;text-align:center;font:700 12px \'Nunito Sans\',system-ui,sans-serif;'
                    f'box-shadow:0 1px 3px rgba(0,0,0,.4)">{int(r.ordre)}</div>')
        detail = (f"<b>{esc(str(r.nom))}</b> ({esc(str(r.vers))})<br>Camion {k}, arrêt n° {int(r.ordre)}<br>"
                  f"Arrivée : {_heure(r.arrivee_min)}<br>Fenêtre : {_fenetre(r.debut_min, r.fin_min)}<br>"
                  f"Livré : {fmt_decimal(r.charge_t, 2)} t")
        folium.Marker(
            coord[r.vers], icon=folium.DivIcon(html=pastille, icon_size=(24, 24), icon_anchor=(12, 12)),
            tooltip=f"{esc(str(r.nom))} · {_heure(r.arrivee_min)}", popup=folium.Popup(detail, max_width=240),
        ).add_to(groupes[k])

    carte.get_root().html.add_child(folium.Element(_legende_html(couleurs)))
    folium.LayerControl(collapsed=False).add_to(carte)
    points = [coord[x] for x in set(sem["de"]) | set(sem["vers"])]
    carte.fit_bounds([[min(p[0] for p in points), min(p[1] for p in points)],
                      [max(p[0] for p in points), max(p[1] for p in points)]], padding=(30, 30))
    return carte


# --------------------------------------------------------------------------- #
# Graphiques Plotly
# --------------------------------------------------------------------------- #
def _afficher_plotly(fig, cle: str) -> None:
    config = {"displayModeBar": False}
    try:
        st.plotly_chart(fig, width="stretch", config=config, key=cle)
    except TypeError:  # Streamlit plus ancien
        st.plotly_chart(fig, use_container_width=True, config=config, key=cle)


def _mise_en_forme(fig, titre: str, hauteur: int):
    fig.update_layout(
        title=dict(text=titre, x=0, font=dict(family="Fraunces, Georgia, serif", size=16, color=C["olive_fonce"])),
        font=dict(family="Nunito Sans, system-ui, sans-serif", size=12, color=C["texte"]),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        height=hauteur, margin=dict(l=4, r=12, t=44, b=8), showlegend=False,
    )
    return fig


def _graphique_charge(resume: pd.DataFrame, cap_t: float, couleurs: dict[int, str]):
    import plotly.graph_objects as go

    d = resume.sort_values("Camion", ascending=False)
    fig = go.Figure(go.Bar(
        x=d["Charge (t)"], y=[f"Camion {k}" for k in d["Camion"]], orientation="h",
        marker_color=[couleurs[int(k)] for k in d["Camion"]],
        text=[f"{fmt_decimal(c, 1)} t" for c in d["Charge (t)"]], textposition="outside", cliponaxis=False,
        hovertemplate="<b>%{y}</b><br>%{x:.2f} t chargées<extra></extra>",
    ))
    fig.add_vline(x=cap_t, line_dash="dot", line_color=C["rouge"], line_width=1,
                  annotation_text=f"Capacité {fmt_decimal(cap_t, 0)} t", annotation_position="top")
    fig.update_xaxes(range=[0, cap_t * 1.15], gridcolor=C["bord"], zeroline=False)
    return _mise_en_forme(fig, "Charge de chaque camion", 120 + 36 * len(d))


def _graphique_fenetres(liv: pd.DataFrame, couleurs: dict[int, str]):
    """Une barre claire par client = sa fenêtre d'ouverture ; le losange = l'heure d'arrivée du camion."""
    import plotly.graph_objects as go

    d = liv.sort_values(["id_camion", "ordre"], ascending=[False, False])
    noms = [f"{n} (camion {int(k)})" for n, k in zip(d["nom"], d["id_camion"])]
    debut = (HEURE_ORIGINE_MIN + d["debut_min"]) / 60
    largeur = (d["fin_min"] - d["debut_min"]) / 60
    arrivee = (HEURE_ORIGINE_MIN + d["arrivee_min"]) / 60
    cols = [couleurs[int(k)] for k in d["id_camion"]]

    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=largeur, y=noms, base=debut, orientation="h", marker_color=cols, opacity=0.3,
        customdata=[_fenetre(a, b) for a, b in zip(d["debut_min"], d["fin_min"])],
        hovertemplate="<b>%{y}</b><br>Fenêtre : %{customdata}<extra></extra>"))
    fig.add_trace(go.Scatter(
        x=arrivee, y=noms, mode="markers", marker=dict(symbol="diamond", size=11, color=cols, line=dict(color="#FFFFFF", width=1.5)),
        customdata=[_heure(m) for m in d["arrivee_min"]],
        hovertemplate="<b>%{y}</b><br>Arrivée : %{customdata}<extra></extra>"))
    h_min, h_max = int(debut.min()) - 1, int(-(-(debut + largeur).max() // 1)) + 1
    fig.update_xaxes(range=[h_min, h_max], tickvals=list(range(h_min, h_max + 1)),
                     ticktext=[f"{h} h" for h in range(h_min, h_max + 1)], gridcolor=C["bord"])
    fig.update_yaxes(automargin=True)
    return _mise_en_forme(fig, "Heure d'arrivée dans la fenêtre de chaque client", 110 + 26 * len(d))


# --------------------------------------------------------------------------- #
# Page
# --------------------------------------------------------------------------- #
metrics = entete_page("M9 – Tournées de livraison", membre=9, module="M9")
base = dict(lire_parametres_session())
defaut = (int(base["camions"]), float(base["cap_camion_t"]), float(base["cout_km_camion"]))
# Paramètres du dernier calcul, lus dans metrics.json (parametres.json si le fichier ne les contient pas, ex. un mock) :
# c'est avec eux qu'on affiche capacité, remplissage et coûts, pour que les résultats restent cohérents.
_ind = (metrics or {}).get("indicateurs") or {}
init = (int(_ind.get("camions_max", defaut[0])), float(_ind.get("capacite_camion_t", defaut[1])),
        float(_ind.get("cout_km_dt", defaut[2])))

section("Paramètres", "Choisissez la flotte et le coût au kilomètre, puis relancez le module.")
with panneau(cle="m9"):
    c1, c2, c3, c4 = st.columns([2, 2, 2, 1.4], vertical_alignment="bottom")
    with c1:
        camions = st.slider("Nombre de camions", 1, 6, init[0], key="m9_camions")
    with c2:
        cap_t = st.number_input("Capacité d'un camion (t)", min_value=1.0, value=init[1], step=1.0, key="m9_cap")
    with c3:
        cout_km = st.number_input("Coût au km (DT)", min_value=0.1, value=init[2], step=0.1, format="%.2f", key="m9_cout")
    with c4:
        bouton_resoudre(run, {**base, "camions": camions, "cap_camion_t": cap_t, "cout_km_camion": cout_km},
                        cle="m9", libelle="Résoudre M9")

def _revenir_reference() -> None:
    """Remet les curseurs aux valeurs de parametres.json et relance M9 avec elles (appelé avant le rechargement de la page)."""
    st.session_state["m9_camions"], st.session_state["m9_cap"], st.session_state["m9_cout"] = defaut
    try:
        run(scenario=scenario_courant(), params=base)
        st.session_state["zp_message"] = ("succes", "M9 recalculé avec les paramètres de référence.")
    except Exception as erreur:
        st.session_state["zp_message"] = ("erreur", f"Le calcul s'est arrêté : {erreur}")


if init != defaut:
    # Le résultat enregistré (celui que lisent l'accueil, la carte et le tableau de bord) n'a pas été calculé avec la référence.
    encart(f"Le résultat enregistré n'est pas celui de la référence : calculé avec {init[0]} camions au plus, "
           f"{fmt_decimal(init[1], 0)} t par camion et {fmt_decimal(init[2], 2)} DT/km "
           f"(référence : {defaut[0]} camions, {fmt_decimal(defaut[1], 0)} t, {fmt_decimal(defaut[2], 2)} DT/km). "
           "L'accueil et les autres pages utilisent ce résultat.", "attention")
    st.button("Revenir à la référence", key="zp-btn-m9-ref", on_click=_revenir_reference)

if (camions, cap_t, cout_km) != init:
    encart("Les paramètres ont été modifiés. Les résultats affichés correspondent au dernier calcul : "
           "cliquez sur « Résoudre M9 » pour les actualiser.", "attention")

section("Résultats", "Dernier calcul du scénario en cours, toutes semaines confondues.")
kpis_indicateurs(metrics, {"km": "Distance totale (km)", "nb_camions": "Camions utilisés (max. par semaine)"})

tournees_brut = lire_sortie(DOSSIER, "tournees.csv")
if (metrics or {}).get("statut") == "infaisable" or tournees_brut is None or tournees_brut.empty:
    vide("Aucune tournée n'a pu être construite : ajoutez des camions ou de la capacité, puis relancez M9."
         if (metrics or {}).get("statut") == "infaisable"
         else "Pas encore de résultat pour ce scénario. Lancez M9 pour afficher la carte et les arrivées.")
    pied_page()
    st.stop()

depot = base["usine"]
clients = lire_donnee_session("clients.csv")
sites = lire_donnee_session("sites_candidats.csv").set_index("id_site")
coord_depot = (float(sites.loc[depot, "lat"]), float(sites.loc[depot, "lon"]))

semaines = sorted(int(s) for s in tournees_brut["semaine"].unique())
semaine = st.selectbox("Semaine", semaines, format_func=lambda s: f"Semaine {s}", key="m9_semaine")

sem = tournees_brut[tournees_brut["semaine"] == semaine]
liv = _livraisons(sem, clients, depot)
resume = _resume_camions(sem, depot, init[1], init[2])
couleurs = _couleurs(list(resume["Camion"]))

serre = liv.loc[liv["marge_min"].idxmin()]
fiche([
    ("Camions utilisés", fmt_nombre(len(resume))),
    ("Clients livrés", fmt_nombre(len(liv))),
    ("Quantité livrée", f"{fmt_decimal(liv['charge_t'].sum(), 1)} t"),
    ("Distance parcourue", f"{fmt_decimal(resume['Distance (km)'].sum(), 1)} km"),
    ("Coût de la semaine", fmt_dt(resume["Coût (DT)"].sum())),
    ("Dernier retour à l'usine", _heure(sem[sem["vers"] == depot]["arrivee_min"].max())),
])

gauche, droite = st.columns([3, 2], gap="large")
with gauche:
    afficher_carte(_construire_carte(sem, liv, clients, depot, str(sites.loc[depot, "ville"]), coord_depot, couleurs),
                   hauteur=HAUTEUR_CARTE)
with droite:
    _afficher_plotly(_graphique_charge(resume, init[1], couleurs), "m9_charge")
    afficher_tableau(resume, formats={"Charge (t)": "%.2f", "Remplissage (%)": "%.0f", "Distance (km)": "%.1f",
                                      "Coût (DT)": "%.0f"},
                     hauteur=38 + 35 * len(resume))

a_savoir(
    f"La marge la plus serrée est chez {serre['nom']} (camion {int(serre['id_camion'])}) : arrivée à {_heure(serre['arrivee_min'])}, "
    f"{fmt_decimal(serre['marge_min'], 0)} min avant la fermeture de la fenêtre ({_fenetre(serre['debut_min'], serre['fin_min'])}). "
    "Les trajets sont tracés en ligne droite entre deux arrêts ; les distances du modèle sont routières (haversine × facteur de détour).",
    titre="À retenir")

section("Arrivées et fenêtres de temps", "Chaque camion doit arriver dans la fenêtre du client (barre claire).")
_afficher_plotly(_graphique_fenetres(liv, couleurs), "m9_fenetres")

section("Détail", "Tableaux téléchargeables.")
onglet_arr, onglet_traj = st.tabs(["Arrivées chez les clients", "Trajets (tournees.csv)"])
with onglet_arr:
    arrivees = pd.DataFrame({
        "Camion": liv["id_camion"], "Arrêt": liv["ordre"], "Client": liv["nom"],
        "Fenêtre du client": [_fenetre(a, b) for a, b in zip(liv["debut_min"], liv["fin_min"])],
        "Arrivée": [_heure(m) for m in liv["arrivee_min"]],
        "Marge avant fermeture (min)": liv["marge_min"], "Livré (t)": liv["charge_t"], "Trajet (km)": liv["distance_km"],
    })
    afficher_tableau(arrivees, formats={"Marge avant fermeture (min)": "%.0f", "Livré (t)": "%.2f", "Trajet (km)": "%.1f"},
                     hauteur=460)
    telecharger_csv(arrivees, f"arrivees_semaine_{semaine}.csv", cle="m9-arrivees")
with onglet_traj:
    afficher_tableau(sem, formats={"distance_km": "%.1f", "arrivee_min": "%.1f", "charge_t": "%.2f"}, hauteur=460)
    telecharger_csv(tournees_brut, "tournees.csv", cle="m9-tournees")

pied_page()