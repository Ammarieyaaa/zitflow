"""ZitFlow - Modèle de page commun (app/page_modele.py).

Chaque page de app/pages/ suit le même squelette (exemple pour M1) :

    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    import streamlit as st
    from app.page_modele import (entete_page, section, panneau, bouton_resoudre, a_savoir,
                                 kpis_indicateurs, afficher_tableau, lire_sortie, pied_page)
    from modules.m1_localisation.optimizer import run

    entete_page("M1 – Localisation des huileries", membre=1, module="M1")

    section("Paramètres", "Modifiez le budget puis relancez le module.")
    with panneau(cle="m1"):
        budget = st.slider("Budget d'ouverture (DT)", 400_000, 1_200_000, 800_000, 50_000)
        bouton_resoudre(run, {"budget_ouverture_dt": budget}, cle="m1")

    section("Résultats")
    huileries = lire_sortie("m1_localisation", "huileries_ouvertes.csv")
    if huileries is not None:
        afficher_tableau(huileries, formats={"cout_fixe_dt": "%.0f"})
    pied_page()

Palette, polices et noms de classes viennent de app/app.py : une page qui utilise ces fonctions
a le même rendu que l'accueil. Le logo et les icônes du menu latéral restent dessinés par app.py.
"""
from __future__ import annotations

import html as _html
import json
import math
import re
import sys
import time
import unicodedata
from datetime import datetime
from functools import lru_cache
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from common.io import read_metrics  # noqa: E402

SCENARIO_PAR_DEFAUT = "reference"

# --------------------------------------------------------------------------- #
# Palette (identique à celle de app.py)
# --------------------------------------------------------------------------- #
C = {
    "fond": "#F7F8F4",
    "carte": "#FFFFFF",
    "bord": "#DDE2D2",
    "texte": "#2E3815",
    "texte_doux": "#5B6638",
    "olive": "#5E6B24",
    "olive_fonce": "#3F4A1C",
    "creme": "#F4F1DC",
    "creme_doux": "#D5DAB2",
    "or": "#C8962E",
    "bleu": "#3C7A8C",
    "vert": "#2E8B6A",
    "rouge": "#B84A39",
    "gris": "#9AA37C",
}

# Couleurs à réutiliser dans les graphiques et les cartes Folium
PALETTE_GRAPHIQUES = [C["olive"], C["or"], C["bleu"], C["vert"], C["olive_fonce"], C["rouge"], C["creme_doux"]]
COULEURS_CARTE = {"ouvert": C["vert"], "ferme": C["gris"], "zone": C["or"], "lien": C["olive"]}

# statut -> (libellé, fond, texte, pastille)
STATUTS = {
    "optimal": ("Optimal", "#E6F2EE", "#1F634B", C["vert"]),
    "faisable": ("Faisable", "#F8EED8", "#7D5B14", C["or"]),
    "mock": ("Simulation", "#E4EFF3", "#255463", C["bleu"]),
    "infaisable": ("Infaisable", "#F7E4E0", "#8A3226", C["rouge"]),
    None: ("En attente", "#F1F3E8", C["texte_doux"], C["gris"]),
}

# ton d'un encart -> (barre, fond, texte)
TONS = {
    "info": (C["bleu"], "#E4EFF3", "#255463"),
    "attention": (C["or"], "#F8EED8", "#7D5B14"),
    "succes": (C["vert"], "#E6F2EE", "#1F634B"),
    "erreur": (C["rouge"], "#F7E4E0", "#8A3226"),
}

# code -> (classe de modèle, titre court, description) : repris de ETAPES dans app.py
MODULES = {
    "M1": ("PLNE", "Localisation des huileries", "Choix des huileries à ouvrir et rattachement de chaque zone, sous contrainte de budget."),
    "M2": ("PL", "Collecte des olives", "Tonnes d'olives envoyées chaque semaine de chaque zone vers chaque huilerie ouverte."),
    "M3": ("PLM", "Production", "Olives triturées ou stockées et lignes lancées par huilerie et par semaine."),
    "M4": ("PLNE", "Personnel", "Saisonniers et intérimaires à embaucher pour couvrir les postes des lignes lancées."),
    "M5": ("PL", "Mélange", "Composition des produits extra vierge, vierge et vierge courante selon l'acidité maximale."),
    "M6": ("PLM", "Conditionnement", "Répartition entre bouteilles, bidons et vrac, et format affecté à chaque ligne."),
    "M7": ("PL", "Marchés", "Quantités vendues par marché et par semaine, selon les demandes et les contrats."),
    "M8": ("PLNE", "Ports export", "Port et chemin routier retenus pour chaque pays d'export, selon la capacité des ports."),
    "M9": ("PLNE", "Tournées", "Trajet de chaque camion livrant les clients tunisiens, avec capacités et fenêtres horaires."),
}
CLASSES = {
    "PL": "Programmation linéaire",
    "PLNE": "Programmation linéaire en nombres entiers",
    "PLM": "Programmation linéaire mixte",
}
MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]


# --------------------------------------------------------------------------- #
# Icônes de page : dessin au trait olive, accents dorés, sans cercle (le logo ZitFlow reste seul médaillon)
# --------------------------------------------------------------------------- #
_T = 'fill="none" stroke="#3F4A1C" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"'
_G = 'fill="none" stroke="#C8962E" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"'
_OR = "#C8962E"
_FOND = "#F7F8F4"  # intérieur des roues et curseurs : couleur du fond de page
_FEUILLE = "M0 0C3-5 11-5 14 0C11 5 3 5 0 0Z"

# Scènes sur une grille de 48 x 48 : trait olive uniforme, accents dorés
ILLUSTRATIONS = {
    # M1 : épingle de carte
    "M1": (f'<path {_T} d="M24 42C24 42 10.5 30 10.5 20a13.5 13.5 0 0 1 27 0C37.5 30 24 42 24 42Z"/>'
           f'<circle cx="24" cy="20" r="4.8" fill="{_OR}"/>'
           f'<ellipse cx="24" cy="44" rx="10" ry="2.2" {_T}/>'),
    # M2 : rameau d'olivier
    "M2": (f'<path {_T} d="M7 42C17 36 26 27 33 16"/>'
           + "".join(f'<path d="{_FEUILLE}" transform="translate({x} {y}) rotate({r})" {_T}/>'
                     for x, y, r in ((15, 35.5, -100), (17.5, 33.5, -8), (25.5, 25.5, -104), (28, 22.5, -10), (33, 16, -54)))
           + f'<ellipse cx="33" cy="35" rx="3.6" ry="4.8" transform="rotate(-25 33 35)" fill="{_OR}"/>'
           f'<path {_G} d="M27 24C30 26 31.5 28 32 30.5"/>'),
    # M3 : huilerie à toit en dents de scie
    "M3": (f'<path {_T} d="M7 41V23l10-7v7l10-7v7l10-7V41Z"/>'
           f'<path {_T} d="M37 41V8h6v33"/><path {_T} d="M4 41H44"/>'
           f'<rect x="12" y="30" width="5" height="7" rx="1" fill="{_OR}"/>'
           f'<rect x="21" y="30" width="5" height="7" rx="1" fill="{_OR}"/>'),
    # M4 : trois personnes
    "M4": (f'<circle cx="24" cy="16" r="6" fill="{_OR}"/>'
           f'<path {_T} d="M12.5 41c0-8 5-13 11.5-13s11.5 5 11.5 13"/>'
           f'<circle cx="9.5" cy="21" r="3.6" {_T}/><path {_T} d="M3 38c0-5 2.4-8.5 6.5-8.5"/>'
           f'<circle cx="38.5" cy="21" r="3.6" {_T}/><path {_T} d="M45 38c0-5-2.4-8.5-6.5-8.5"/>'),
    # M5 : deux filets qui se rejoignent en une goutte
    "M5": (f'<circle cx="11" cy="8" r="3.4" {_T}/><circle cx="37" cy="8" r="3.4" {_T}/>'
           f'<path {_T} d="M11 11.5C11 21 24 19 24 28M37 11.5C37 21 24 19 24 28"/>'
           f'<path d="M24 28s7.5 7.2 7.5 11.2a7.5 7.5 0 0 1-15 0C16.5 35.2 24 28 24 28Z" fill="{_OR}"/>'),
    # M6 : bouteille et bidon
    "M6": (f'<path {_T} d="M8 41V27l3.5-5v-8h6v8L21 27V41Z"/>'
           f'<rect x="11" y="9" width="7" height="4.5" rx="1" fill="{_OR}"/>'
           f'<rect x="10.8" y="31" width="8.4" height="5.5" rx="1" fill="{_OR}"/>'
           f'<path {_T} d="M27 41V24l4.5-5h7L43 24V41Z"/><path {_T} d="M31.5 19v-5h7v5"/>'
           f'<path d="M35 28s3 3.2 3 5.3a3 3 0 0 1-6 0c0-2.1 3-5.3 3-5.3Z" fill="{_OR}"/>'),
    # M7 : étal de marché
    "M7": (f'<path {_T} d="M7 22 10 10H38L41 22"/>'
           f'<path {_T} d="M7 22q5.67 7 11.33 0 5.67 7 11.34 0 5.67 7 11.33 0"/>'
           f'<path {_T} d="M10 30V41H38V30"/>'
           + "".join(f'<circle cx="{x}" cy="36" r="2.6" fill="{_OR}"/>' for x in (17.5, 24, 30.5))),
    # M8 : cargo chargé de conteneurs
    "M8": (f'<path {_T} d="M5 30H43L38 40H10Z"/>'
           f'<rect x="12" y="20" width="8" height="8" rx="1" fill="{_OR}"/>'
           f'<rect x="21.5" y="20" width="8" height="8" rx="1" fill="{_OR}"/>'
           f'<path {_T} d="M33 30V21h6v9"/>'
           f'<path {_T} d="M6 44c2.5-2 5-2 7.5 0s5 2 7.5 0 5-2 7.5 0 5 2 7.5 0 5-2 7.5 0"/>'),
    # M9 : camion de livraison
    "M9": (f'<path {_T} d="M5 13H27V34H5Z"/><path {_T} d="M27 19H35L42 26.5V34H27Z"/>'
           f'<path d="M30.5 22.5h3.6l3.2 4h-6.8Z" fill="{_OR}"/>'
           f'<circle cx="14" cy="36" r="4.4" fill="{_FOND}" stroke="#3F4A1C" stroke-width="2"/>'
           f'<circle cx="35" cy="36" r="4.4" fill="{_FOND}" stroke="#3F4A1C" stroke-width="2"/>'
           f'<circle cx="14" cy="36" r="1.3" fill="{_OR}"/><circle cx="35" cy="36" r="1.3" fill="{_OR}"/>'),
    # Import : document avec flèche entrante
    "import": (f'<path {_T} d="M19 6H31L40 15V42H19Z"/><path {_T} d="M31 6V15H40"/>'
               f'<path {_T} d="M26 35H34"/>'
               f'<path {_G} d="M4 25H27M21 19l6 6-6 6"/>'),
    # Carte : carte dépliée avec une épingle dorée
    "carte": (f'<path {_T} d="M6 12L17 8L31 12L42 8V36L31 40L17 36L6 40Z"/>'
              f'<path {_T} d="M17 8V36M31 12V40" stroke-opacity=".55"/>'
              f'<path {_G} d="M24 31C24 31 17.5 25.5 17.5 21a6.5 6.5 0 0 1 13 0C30.5 25.5 24 31 24 31Z"/>'
              f'<circle cx="24" cy="21" r="2" fill="{_OR}"/>'),
    # Scénarios : trois curseurs de réglage
    "scenarios": (f'<path {_T} d="M7 13H41M7 24H41M7 35H41"/>'
                  f'<circle cx="16" cy="13" r="3.8" fill="{_FOND}" stroke="{_OR}" stroke-width="2"/>'
                  f'<circle cx="31" cy="24" r="3.8" fill="{_FOND}" stroke="{_OR}" stroke-width="2"/>'
                  f'<circle cx="22" cy="35" r="3.8" fill="{_FOND}" stroke="{_OR}" stroke-width="2"/>'),
    # Tableau de bord : quatre cadrans
    "tableau": (f'<rect x="6" y="6" width="16" height="16" rx="2.5" {_T}/><rect x="26" y="6" width="16" height="16" rx="2.5" {_T}/>'
                f'<rect x="6" y="26" width="16" height="16" rx="2.5" {_T}/><rect x="26" y="26" width="16" height="16" rx="2.5" {_T}/>'
                f'<path {_G} d="M10 16H17"/><path {_G} d="M31 18v-4M34 18v-7M37 18v-5"/>'
                f'<path {_G} d="M10 38l4-4 3 2.5 4-5"/><circle cx="34" cy="34" r="4" {_G}/>'),
}
# Autres pages : la goutte d'huile
ILLUSTRATIONS[None] = (f'<path {_T} d="M24 7C24 7 36 21 36 29a12 12 0 0 1-24 0C12 21 24 7 24 7Z"/>'
                       f'<path {_G} d="M18 30c0-4 1.8-7.4 4.4-10"/>')


@lru_cache(maxsize=None)
def _icone_page(cle: str | None) -> str:
    """Icône de la page, dessinée seule (ni disque ni anneau)."""
    scene = ILLUSTRATIONS.get(cle, ILLUSTRATIONS[None])
    return ("<svg class='zp-medal' xmlns='http://www.w3.org/2000/svg' viewBox='0 0 48 48' width='60' height='60' aria-hidden='true'>"
            f"{scene}</svg>")


def _rameau() -> str:
    """Décor animé de l'en-tête : un rameau d'olivier qui se balance doucement. Purement décoratif."""
    feuilles = "".join(
        f"<g transform='translate({x} {y}) rotate({r})'><path class='zp-feuille' style='animation-delay:{d}s' "
        f"d='M0 0C7-10 23-10 32 0C23 9 7 9 0 0Z' fill='{c}'/></g>"
        for x, y, r, c, d in (
            (180, 30, 150, C["olive"], 0), (160, 35, -135, C["gris"], -1.2), (138, 40, 128, C["gris"], -2.1),
            (116, 41, -122, C["olive"], -.6), (92, 40, 140, C["olive"], -1.7), (68, 36, -145, C["gris"], -2.6),
            (42, 29, 178, C["olive"], -.9),
        )
    )
    olives = "".join(
        f"<path d='M{x} {y}q-2 8 0 14' fill='none' stroke='{C['olive_fonce']}' stroke-width='1.2'/>"
        f"<ellipse cx='{x}' cy='{y + 21}' rx='6' ry='8' fill='{c}'/>"
        f"<ellipse cx='{x - 2}' cy='{y + 18}' rx='1.4' ry='2.4' fill='#FFFFFF' opacity='.45'/>"
        for x, y, c in ((149, 38, C["or"]), (104, 41, C["olive_fonce"]), (80, 38, C["or"]))
    )
    return ("<svg class='zp-deco' xmlns='http://www.w3.org/2000/svg' viewBox='0 0 220 100' width='220' height='100' aria-hidden='true'>"
            f"<g class='zp-branche'><path d='M218 18C170 44 100 50 30 28' fill='none' stroke='{C['olive_fonce']}' "
            f"stroke-width='2' stroke-linecap='round'/>{feuilles}{olives}</g></svg>")


def _cle_icone(titre: str, module: str | None) -> str | None:
    """Icône d'une page : le code du module, sinon un mot du titre (Import, Carte, Scénarios, Tableau de bord)."""
    if module and module in ILLUSTRATIONS:
        return module
    mots = unicodedata.normalize("NFD", titre).encode("ascii", "ignore").decode().lower()
    for cle, mot in (("import", "import"), ("carte", "carte"), ("scenarios", "scenario"), ("tableau", "tableau")):
        if mot in mots:
            return cle
    return None


# --------------------------------------------------------------------------- #
# Style : polices, fond, barre latérale olive, cartes (classes préfixées zp-)
# --------------------------------------------------------------------------- #
CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:ital,opsz,wght@0,9..144,300;0,9..144,400;0,9..144,600;0,9..144,700;1,9..144,300;1,9..144,400&family=Nunito+Sans:wght@400;600;700&display=swap');

html, body, [class*="css"], .stApp {{ font-family: 'Nunito Sans', system-ui, sans-serif; }}
.stApp {{ background: {C['fond']}; color: {C['texte']}; }}
.stApp :where(p, li, label, span) {{ color: {C['texte']}; }}
header[data-testid="stHeader"] {{ background: transparent; }}
#MainMenu, footer {{ visibility: hidden; }}
.block-container {{ padding-top: 1.4rem; padding-bottom: 3rem; max-width: 1240px; }}

/* ---------- Barre latérale : fond olive (le logo et les icônes sont ajoutés par app.py) ---------- */
section[data-testid="stSidebar"] {{ background-color: {C['olive_fonce']}; }}
section[data-testid="stSidebar"] > div,
section[data-testid="stSidebar"] [data-testid="stSidebarContent"] {{ background: transparent; }}
section[data-testid="stSidebar"] * {{ color: {C['creme']} !important; }}
section[data-testid="stSidebar"] a {{ border-radius: 8px; }}
section[data-testid="stSidebar"] a:hover {{ background: rgba(244,241,220,.12); }}
section[data-testid="stSidebar"] a[aria-current="page"] {{ background: #6B7A32; }}

/* ---------- En-tête de page ---------- */
.zp-head {{
  display: flex; align-items: center; gap: 1.2rem;
  padding: .3rem 0 1.3rem 0; border-bottom: 1px solid {C['bord']};
}}
.zp-medal {{ flex: none; }}
.zp-titles {{ flex: 1; min-width: 0; }}
.zp-deco {{ flex: none; align-self: flex-start; overflow: visible; }}
.zp-branche {{ transform-origin: 218px 18px; animation: zp-balance 6s ease-in-out infinite; }}
.zp-feuille {{ transform-origin: 0 0; animation: zp-frisson 3.4s ease-in-out infinite; }}
@keyframes zp-balance {{ 0%, 100% {{ transform: rotate(-2deg); }} 50% {{ transform: rotate(2.5deg); }} }}
@keyframes zp-frisson {{ 0%, 100% {{ transform: rotate(-4deg); }} 50% {{ transform: rotate(4deg); }} }}
@media (prefers-reduced-motion: reduce) {{ .zp-branche, .zp-feuille {{ animation: none; }} }}
.zp-titles h1 {{
  font-family: 'Fraunces', Georgia, serif; font-weight: 700; font-size: 2.3rem;
  line-height: 1.1; letter-spacing: -.3px; margin: 0; padding: 0;
}}
.stApp .zp-titles h1, .stApp .zp-titles h1 span {{ color: {C['olive_fonce']}; }}
.stApp .zp-titles h1 .zp-code {{ color: {C['olive_fonce']}; }}
.zp-titles p {{ margin: .4rem 0 0 0; font-size: 1.03rem; line-height: 1.45; max-width: 62ch; }}
.stApp .zp-titles p {{ color: {C['texte_doux']}; }}
.zp-meta {{ display: flex; flex-wrap: wrap; margin-top: .7rem; font-size: .9rem; }}
.zp-meta span {{ padding: 0 1rem; border-left: 1px solid {C['bord']}; }}
.zp-meta span:first-child {{ padding-left: 0; border-left: 0; }}
.zp-meta b {{ font-weight: 700; margin-right: .4rem; }}
.stApp .zp-meta span {{ color: {C['texte_doux']}; }}
.stApp .zp-meta b {{ color: {C['texte']}; }}

/* ---------- Titres de section ---------- */
.zp-h2 {{ margin: 1.8rem 0 .75rem 0; display: flex; align-items: baseline; gap: .8rem; flex-wrap: wrap; }}
.zp-h2 strong {{ font-family: 'Fraunces', Georgia, serif; font-size: 1.4rem; font-weight: 700; }}
.zp-h2 span {{ font-size: .93rem; }}
.stApp .zp-h2 strong {{ color: {C['olive_fonce']}; }}
.stApp .zp-h2 span {{ color: {C['texte_doux']}; }}

/* ---------- Bandeau de chiffres : écrit à même la page, sans cases ni filets ---------- */
.zp-kpis {{ display: flex; flex-wrap: wrap; justify-content: space-between; gap: 1rem 2.5rem; margin-top: 1.3rem; padding: 0 .15rem; }}
.zp-klab {{ display: block; font-family: 'Fraunces', Georgia, serif; font-style: italic; font-weight: 300; font-size: 1rem; margin-bottom: .15rem; }}
.zp-kpi b {{
  display: flex; align-items: center; width: fit-content; min-height: 2.6rem; padding-bottom: .3rem;
  font-family: 'Fraunces', Georgia, serif; font-size: 1.85rem; line-height: 1.05; font-weight: 600;
}}
.zp-kpi b.zp-sm {{ font-size: 1.25rem; }}
.zp-kpi:nth-child(2) b {{ background: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 8' preserveAspectRatio='none'%3E%3Cpath d='M2 6C25 2 55 1 98 4' fill='none' stroke='%23C8962E' stroke-width='2.2' stroke-linecap='round'/%3E%3C/svg%3E") left bottom / 100% 8px no-repeat; min-width: 3.5rem; }}
.stApp .zp-kpi b {{ color: {C['olive_fonce']}; }}
.stApp .zp-klab {{ color: {C['texte_doux']}; }}
.zp-pill {{
  display: inline-flex; align-items: center; gap: .55rem;
  font-family: 'Fraunces', Georgia, serif; font-size: 1.4rem; font-weight: 600;
}}
.zp-pill i {{ width: 11px; height: 15px; flex: none; border-radius: 50%; transform: rotate(32deg); display: inline-block; }}

/* ---------- Fiche : deux colonnes, filet léger entre les lignes ---------- */
.zp-fiche {{
  display: grid; grid-auto-flow: column; grid-template-rows: repeat(var(--r, 2), auto);
  grid-template-columns: 1fr 1fr; column-gap: 3rem; margin-top: .9rem;
}}
.zp-ligne {{
  display: flex; justify-content: space-between; align-items: baseline; gap: 1rem;
  padding: .6rem .15rem; border-bottom: 1px solid #EEF1E6;
}}
.zp-ligne span {{ font-size: .97rem; }}
.zp-ligne b {{ font-family: 'Fraunces', Georgia, serif; font-size: 1.15rem; font-weight: 600; white-space: nowrap; }}
.stApp .zp-ligne span {{ color: {C['texte_doux']}; }}
.stApp .zp-ligne b {{ color: {C['olive_fonce']}; }}

/* ---------- Panneau de paramètres ---------- */
div[class*="st-key-zp-panel"] {{
  background: {C['carte']}; border: 1px solid {C['bord']}; border-radius: 10px; padding: 1rem 1.3rem 1.1rem 1.3rem;
}}
.zp-ptitle {{ font-weight: 700; font-size: .95rem; margin-bottom: .2rem; }}
.stApp .zp-ptitle {{ color: {C['olive_fonce']}; }}

/* ---------- Encarts, remarques, pages vides ---------- */
.zp-note {{
  display: flex; align-items: center; gap: .65rem; margin: 1rem 0 .2rem 0;
  padding: 0 .15rem; font-size: .95rem; line-height: 1.4;
}}
.zp-note::before {{ content: ""; width: 9px; height: 13px; border-radius: 50%; transform: rotate(32deg); background: var(--p); flex: none; }}
.stApp .zp-note {{ color: var(--t); }}
.zp-aside {{
  margin: 1rem 0; padding: .35rem 0 .35rem 1.1rem; border-left: 3px solid {C['or']}; max-width: 70ch;
}}
.zp-aside b {{ display: block; font-size: .85rem; margin-bottom: .15rem; }}
.zp-aside p {{ margin: 0; font-family: 'Fraunces', Georgia, serif; font-style: italic; font-weight: 300; font-size: 1.05rem; line-height: 1.5; }}
.stApp .zp-aside b {{ color: {C['or']}; filter: brightness(.72); }}
.zp-vide {{
  margin: 1rem 0; padding: 1.8rem 1.2rem; text-align: center;
  font-family: 'Fraunces', Georgia, serif; font-style: italic; font-weight: 300;
}}
.stApp .zp-vide {{ color: {C['texte_doux']}; }}
.zp-pied {{
  display: flex; justify-content: space-between; flex-wrap: wrap; gap: .5rem;
  margin-top: 2.6rem; padding-top: .8rem; border-top: 1px solid {C['bord']}; font-size: .85rem;
}}
.stApp .zp-pied span {{ color: {C['texte_doux']}; }}

/* ---------- Boutons ---------- */
div[class*="st-key-zp-btn"] button {{
  background: linear-gradient(180deg, {C['olive']}, {C['olive_fonce']}); border: 0;
  border-radius: 10px; padding: .55rem 1.4rem; font-weight: 700; font-size: 1rem;
}}
div[class*="st-key-zp-btn"] button:hover {{ background: {C['olive_fonce']}; }}
div[class*="st-key-zp-btn"] button:focus-visible {{ outline: 3px solid {C['or']}; }}
div[class*="st-key-zp-btn"] button, div[class*="st-key-zp-btn"] button p {{ color: {C['creme']}; }}
div[class*="st-key-zp-btn"] button p::before {{
  content: ""; display: inline-block; margin-right: .65rem; vertical-align: -1px;
  border-left: 11px solid {C['creme']}; border-top: 6px solid transparent; border-bottom: 6px solid transparent;
}}
div[class*="st-key-zp-dl"] button {{
  background: {C['carte']}; border: 1px solid {C['olive']}; border-radius: 10px; font-weight: 600;
}}
div[class*="st-key-zp-dl"] button, div[class*="st-key-zp-dl"] button p {{ color: {C['olive_fonce']}; }}
div[class*="st-key-zp-dl"] button:focus-visible {{ outline: 3px solid {C['or']}; }}

/* ---------- Composants Streamlit ---------- */
button[data-baseweb="tab"] p {{ font-weight: 600; }}
button[data-baseweb="tab"][aria-selected="true"] p {{ color: {C['olive_fonce']}; }}
div[data-baseweb="tab-highlight"] {{ background-color: {C['or']}; }}
[data-testid="stExpander"] details {{ background: {C['carte']}; border: 1px solid {C['bord']}; border-radius: 10px; }}
[data-testid="stSelectbox"] div:has(> input), [data-testid="stSelectbox"] div:has(> div > input) {{ background-color: {C['carte']} !important; border-color: {C['bord']}; }}
[data-testid="stSelectbox"] input, [data-testid="stSelectbox"] svg {{ color: {C['texte']} !important; fill: {C['texte']} !important; -webkit-text-fill-color: {C['texte']} !important; }}
div[data-baseweb="select"] * {{ color: {C['texte']} !important; }}
ul[role="listbox"], ul[role="listbox"] li {{ background-color: {C['carte']} !important; color: {C['texte']} !important; }}

@media (max-width: 1000px) {{
  .zp-titles h1 {{ font-size: 1.8rem; }}
  .zp-deco {{ display: none; }}
  .zp-fiche {{ grid-auto-flow: row; grid-template-rows: none; grid-template-columns: 1fr; }}
}}
</style>
"""


def html(contenu: str) -> None:
    """Affiche du HTML sans que Markdown le prenne pour du code (indentation, lignes vides)."""
    st.markdown("\n".join(l.strip() for l in contenu.splitlines() if l.strip()), unsafe_allow_html=True)


def injecter_style() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


# --------------------------------------------------------------------------- #
# Scénario, données d'entrée, sorties
# --------------------------------------------------------------------------- #
def scenario_courant() -> str:
    """Scénario choisi sur l'accueil, partagé entre toutes les pages par st.session_state."""
    return st.session_state.get("scenario", SCENARIO_PAR_DEFAUT)


def lire_donnee_session(nom_fichier: str):
    """DataFrame d'entrée : celui de la page Import s'il existe, sinon le fichier de data/ (common.io.read_data).

    Convention avec la page Import : st.session_state["donnees"] = {"zones.csv": DataFrame, ...}
    """
    importees = st.session_state.get("donnees") or {}
    if nom_fichier in importees:
        return importees[nom_fichier]
    from common.io import read_data

    return read_data(nom_fichier)


donnee = lire_donnee_session  # ancien nom, gardé pour ne rien casser


def lire_parametres_session() -> dict:
    """Paramètres globaux : ceux importés en session (Import) sinon data/parametres.json."""
    importes = st.session_state.get("parametres")
    if isinstance(importes, dict):
        return importes
    donnees = st.session_state.get("donnees") or {}
    if isinstance(donnees.get("parametres.json"), dict):
        return donnees["parametres.json"]
    try:
        from common.io import load_params

        return load_params()
    except Exception:
        return json.loads((ROOT / "data" / "parametres.json").read_text(encoding="utf-8"))


def lire_sortie(dossier: str, fichier: str):
    """CSV d'un module : outputs/<scénario>/<dossier>/<fichier>, puis mocks/<dossier>/ en secours.

    Exemple : lire_sortie("m1_localisation", "huileries_ouvertes.csv"). Renvoie None si absent.
    """
    import pandas as pd

    for base in (ROOT / "outputs" / scenario_courant(), ROOT / "mocks"):
        chemin = base / dossier / fichier
        if chemin.is_file():
            return pd.read_csv(chemin)
    return None


def _charger_metrics(module: str) -> tuple[dict | None, Path | None]:
    """metrics.json du module et son chemin : outputs/<scénario>/mX_*/ d'abord, mocks/mX_*/ en secours.

    Un résultat venant de mocks/ est toujours présenté avec le statut « mock ».
    """
    numero = module[1:]
    scenario = scenario_courant()
    for dossier, est_mock in ((ROOT / "outputs" / scenario, False), (ROOT / "mocks", True)):
        for fichier in sorted(dossier.glob(f"m{numero}_*/metrics.json")):
            try:
                m = json.loads(fichier.read_text(encoding="utf-8"))
            except Exception:
                m = {"statut": "infaisable"}
            return ({**m, "statut": "mock"} if est_mock else m), fichier
    try:  # dernier recours : la fonction commune du dépôt
        return read_metrics(module, scenario), None
    except Exception:
        return None, None


def _taille_modele(m: dict) -> tuple[int, int] | None:
    """(variables, contraintes) si metrics.json les contient, sous l'un des noms usuels."""
    sources = [m, m.get("indicateurs") or {}, m.get("taille_modele") or m.get("taille") or {}]

    def cherche(*noms):
        for s in sources:
            if isinstance(s, dict):
                for nom in noms:
                    v = s.get(nom)
                    if isinstance(v, (int, float)) and not isinstance(v, bool):
                        return int(v)
        return None

    nv = cherche("nb_variables", "n_variables", "variables", "nb_vars", "num_vars")
    nc = cherche("nb_contraintes", "n_contraintes", "contraintes", "nb_constraints", "num_constrs")
    return (nv, nc) if nv is not None and nc is not None else None


def _quand(chemin: Path) -> str:
    t = datetime.fromtimestamp(chemin.stat().st_mtime)
    heure = f"{t.hour} h {t.minute:02d}"
    if t.date() == datetime.now().date():
        return f"aujourd'hui à {heure}"
    return f"le {t.day} {MOIS[t.month - 1]} à {heure}"


# --------------------------------------------------------------------------- #
# Mise en forme des nombres (809 546 DT)
# --------------------------------------------------------------------------- #
def fmt_nombre(valeur) -> str:
    try:
        return f"{float(valeur):,.0f}".replace(",", "\u202f")
    except Exception:
        return "n/d"


def fmt_dt(valeur) -> str:
    texte = fmt_nombre(valeur)
    return texte if texte == "n/d" else f"{texte}\u00a0DT"


def fmt_decimal(valeur, chiffres: int = 2) -> str:
    try:
        return f"{float(valeur):,.{chiffres}f}".replace(",", "\u202f").replace(".", ",")
    except Exception:
        return "n/d"


def _fmt_auto(valeur) -> str:
    if isinstance(valeur, bool) or not isinstance(valeur, (int, float)):
        return str(valeur)
    if float(valeur).is_integer() or abs(valeur) >= 1000:
        return fmt_nombre(valeur)
    return fmt_decimal(valeur)


# --------------------------------------------------------------------------- #
# Éléments de page
# --------------------------------------------------------------------------- #
def badge_statut(statut: str | None) -> str:
    libelle, _, texte, point = STATUTS.get(statut, STATUTS[None])
    return f'<span class="zp-pill" style="color:{texte}"><i style="background:{point}"></i>{libelle}</span>'


def encart(texte: str, ton: str = "info") -> None:
    """Message court dans la charte : ton = info, attention, succes ou erreur."""
    barre, fond, couleur = TONS.get(ton, TONS["info"])
    html(f'<div class="zp-note" style="--p:{barre};--f:{fond};--t:{couleur}">{_html.escape(str(texte))}</div>')


def a_savoir(texte: str, titre: str = "À savoir") -> None:
    """Remarque rédigée à la main sous un résultat : pourquoi ce chiffre, ce qu'il faut en retenir."""
    html(f'<div class="zp-aside"><b>{_html.escape(titre)}</b><p>{_html.escape(texte)}</p></div>')


def vide(texte: str = "Rien à afficher pour l'instant. Lancez le module pour voir les résultats ici.") -> None:
    html(f'<div class="zp-vide">{_html.escape(texte)}</div>')


def section(titre: str, aide: str | None = None) -> None:
    """Titre de section en Fraunces, avec une phrase d'aide facultative à côté."""
    complement = f"<span>{_html.escape(aide)}</span>" if aide else ""
    html(f'<div class="zp-h2"><strong>{_html.escape(titre)}</strong>{complement}</div>')


def fiche(lignes: list[tuple[str, str]]) -> None:
    """Fiche de chiffres en deux colonnes : liste de (libellé, valeur). La valeur peut contenir du HTML."""
    corps = "".join(f'<div class="zp-ligne"><span>{lab}</span><b>{val}</b></div>' for lab, val in lignes)
    html(f'<div class="zp-fiche" style="--r:{max(1, math.ceil(len(lignes) / 2))}">{corps}</div>')


def kpis_indicateurs(metrics: dict | None, libelles: dict[str, str] | None = None) -> None:
    """Affiche metrics["indicateurs"] en fiche. `libelles` = {clé: libellé} pour choisir l'ordre et les noms."""
    indicateurs = (metrics or {}).get("indicateurs") or {}
    cles = [k for k in (libelles or indicateurs) if k in indicateurs]
    lignes = [
        (_html.escape((libelles or {}).get(k) or k.replace("_", " ").capitalize()), _html.escape(_fmt_auto(indicateurs[k])))
        for k in cles
    ]
    if lignes:
        fiche(lignes)


def panneau(titre: str | None = None, cle: str = "params"):
    """Carte blanche pour les paramètres : `with panneau("Paramètres", cle="m1"): ...`"""
    contenant = st.container(key=f"zp-panel-{cle}")
    if titre:
        with contenant:
            html(f'<div class="zp-ptitle">{_html.escape(titre)}</div>')
    return contenant


def afficher_tableau(df, formats: dict[str, str] | None = None, hauteur: int | None = None) -> None:
    """Tableau pleine largeur sans index. `formats` = {colonne: "%.0f"} pour les colonnes numériques."""
    config = {
        col: st.column_config.NumberColumn(format=f)
        for col, f in (formats or {}).items() if col in df.columns
    }
    # Hauteur transmise seulement si elle est donnée : Streamlit refuse height=None.
    options = {"height": hauteur} if hauteur is not None else {}
    try:
        st.dataframe(df, hide_index=True, width="stretch", column_config=config, **options)
    except TypeError:  # Streamlit plus ancien
        st.dataframe(df, hide_index=True, use_container_width=True, column_config=config, **options)


def telecharger_csv(df, nom_fichier: str, cle: str = "csv", libelle: str = "Télécharger le CSV") -> None:
    st.download_button(
        libelle, df.to_csv(index=False).encode("utf-8"), file_name=nom_fichier,
        mime="text/csv", key=f"zp-dl-{cle}",
    )


def pied_page(texte: str = "ZitFlow, campagne oléicole 2026/2027") -> None:
    """Petite ligne de fin de page (facultative)."""
    html(f'<div class="zp-pied"><span>{_html.escape(texte)}</span><span>Scénario « {_html.escape(scenario_courant())} »</span></div>')


# --------------------------------------------------------------------------- #
# Carte Folium (centrée sur la Tunisie)
# --------------------------------------------------------------------------- #
def carte_base(centre: tuple[float, float] = (35.5, 10.2), zoom: int = 6):
    """Fond de carte clair ; ajoutez ensuite vos marqueurs avec les couleurs de COULEURS_CARTE."""
    import folium

    return folium.Map(location=list(centre), zoom_start=zoom, tiles="CartoDB positron", control_scale=True)


def afficher_carte(carte, hauteur: int = 480) -> None:
    try:
        from streamlit_folium import st_folium

        st_folium(carte, height=hauteur, use_container_width=True, returned_objects=[])
    except ImportError:
        import streamlit.components.v1 as components

        components.html(carte._repr_html_(), height=hauteur)


# --------------------------------------------------------------------------- #
# Lancement d'un module
# --------------------------------------------------------------------------- #
def bouton_resoudre(run, params: dict | None = None, cle: str = "module",
                    libelle: str = "Résoudre ce module") -> None:
    """Bouton qui appelle run(scenario, params), puis recharge la page pour afficher le nouveau statut."""
    if not st.button(libelle, key=f"zp-btn-{cle}"):
        return
    debut = time.perf_counter()
    try:
        with st.spinner("Résolution en cours…"):
            run(scenario=scenario_courant(), params=params)
        st.session_state["zp_message"] = (
            "succes", f"Résolution terminée en {fmt_decimal(time.perf_counter() - debut, 1)} s pour le scénario « {scenario_courant()} ».")
    except Exception as erreur:
        st.session_state["zp_message"] = ("erreur", f"Le calcul s'est arrêté : {erreur}")
    st.rerun()


# --------------------------------------------------------------------------- #
# En-tête (à appeler en premier dans chaque page)
# --------------------------------------------------------------------------- #
def _configurer_page(titre: str) -> None:
    try:
        st.set_page_config(page_title=f"ZitFlow · {titre}", layout="wide")
    except Exception:
        pass  # déjà fait par app.py : st.set_page_config ne peut être appelé qu'une fois


def _bandeau_resultat(m: dict | None) -> None:
    statut = m.get("statut") if m else None
    objectif = m.get("objectif") if m else None
    temps = m.get("temps_resolution_s") if m else None
    taille = _taille_modele(m) if m else None
    colonnes = [
        ("Statut", badge_statut(statut), ""),
        ("Objectif (DT)", "—" if objectif is None else fmt_nombre(objectif), ""),
        ("Temps de résolution", "—" if temps is None else f"{fmt_decimal(temps, 2)}\u00a0s", ""),
        ("Taille du modèle", "—" if taille is None else f"{fmt_nombre(taille[0])} var. · {fmt_nombre(taille[1])} contr.",
         ' class="zp-sm"'),
    ]
    cases = "".join(f'<div class="zp-kpi"><span class="zp-klab">{lab}</span><b{attr}>{val}</b></div>' for lab, val, attr in colonnes)
    html(f'<div class="zp-kpis">{cases}</div>')


def entete_page(titre: str, membre: int, module: str | None = None, *,
                description: str | None = None, surtitre: str | None = None) -> dict | None:
    """Titre, scénario en cours et, pour une page de module, statut et chiffres de metrics.json.

    - module : "M1" à "M9" (pages de modules). Pour Import, Carte, Scénarios, etc., laisser vide.
    - description : remplace la phrase par défaut sous le titre.
    - surtitre : petite mention ajoutée sur la ligne du scénario (pages sans module).
    - membre : gardé pour compatibilité avec les pages existantes ; il n'est plus affiché.
    L'icône de page dépend du module, ou du titre pour Import, Carte, Scénarios et Tableau de bord.
    Renvoie le contenu de metrics.json (ou None) pour que la page puisse s'en servir.
    """
    _configurer_page(titre)
    injecter_style()
    st.session_state.setdefault("scenario", SCENARIO_PAR_DEFAUT)

    module = module.upper() if module else None
    info = MODULES.get(module) if module else None
    m, chemin = _charger_metrics(module) if info else (None, None)

    meta = []
    if info:
        reste = re.sub(r"^\s*M\d\s*(?:[–—·:\-]\s*|\s+)", "", titre).strip() or info[1]
        titre = f"{module} · {reste}"
        meta.append(f'<span title="{CLASSES.get(info[0], "")}"><b>Modèle</b>{info[0]}</span>')
        texte = description if description is not None else info[2]
    else:
        if surtitre:
            meta.append(f"<span>{_html.escape(surtitre)}</span>")
        texte = description or ""
    meta.append(f"<span><b>Scénario</b>{_html.escape(scenario_courant())}</span>")
    if chemin is not None and m and m.get("statut") != "mock":
        meta.append(f"<span><b>Dernier calcul</b>{_quand(chemin)}</span>")

    titre_html = re.sub(r"^(M[1-9] ·)", r'<span class="zp-code">\1</span>', _html.escape(titre))
    paragraphe = f"<p>{_html.escape(texte)}</p>" if texte else ""
    html(f"""
    <div class="zp-head">
      {_icone_page(_cle_icone(titre, module))}
      <div class="zp-titles">
        <h1>{titre_html}</h1>
        {paragraphe}
        <div class="zp-meta">{"".join(meta)}</div>
      </div>
      {_rameau()}
    </div>
    """)

    if info:
        _bandeau_resultat(m)
        if m is None:
            encart(f"{module} n'a pas encore été lancé pour le scénario « {scenario_courant()} ».", "attention")
        elif m.get("statut") == "mock":
            encart(f"{module} : résultats de simulation (mock), module pas encore implémenté.", "info")
        elif m.get("statut") == "infaisable":
            encart("Aucune solution avec ces paramètres : assouplissez une contrainte et relancez.", "erreur")

    message = st.session_state.pop("zp_message", None)
    if message:
        encart(message[1], message[0])
    return m