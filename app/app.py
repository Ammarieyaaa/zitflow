"""ZitFlow - Page d'accueil (app/app.py).

Lancer avec :  streamlit run app/app.py
Lit outputs/<scenario>/m<N>_*/metrics.json (puis mocks/m<N>_*/metrics.json en secours)
et appelle orchestrator.run_all.run_chain pour "Tout lancer".
"""
from __future__ import annotations

import base64
import io
import math
import json
import mimetypes
import sys
from pathlib import Path
from urllib.parse import quote

import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from common.io import read_data  # noqa: E402

st.set_page_config(
    page_title="ZitFlow · De l'oliveraie au client",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --------------------------------------------------------------------------- #
# Palette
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
}

# --------------------------------------------------------------------------- #
# Icônes (SVG 24x24, remplies avec la couleur courante)
# --------------------------------------------------------------------------- #
I_PIN = '<path d="M12 2a7 7 0 0 0-7 7c0 5 7 13 7 13s7-8 7-13a7 7 0 0 0-7-7zm0 9.5a2.5 2.5 0 1 1 0-5 2.5 2.5 0 0 1 0 5z"/>'
I_OLIVE = ('<path d="M11.2 22V11h1.6v11z"/><ellipse cx="7.2" cy="9" rx="4.2" ry="2" transform="rotate(-40 7.2 9)"/>'
           '<ellipse cx="16.8" cy="9" rx="4.2" ry="2" transform="rotate(40 16.8 9)"/><ellipse cx="12" cy="5" rx="2" ry="4"/>')
I_FACTORY = '<path d="M3 21V10l5 3v-3l5 3V4h4v17z"/>'
I_PEOPLE = ('<circle cx="12" cy="7" r="3.2"/><path d="M5 20c0-4 3-6.5 7-6.5s7 2.5 7 6.5z"/>'
            '<circle cx="4.6" cy="9.5" r="2.2"/><circle cx="19.4" cy="9.5" r="2.2"/>')
I_BLEND = ('<rect x="2.5" y="8" width="8.5" height="13" rx="2"/><rect x="13" y="8" width="8.5" height="13" rx="2"/>'
           '<rect x="4.5" y="3.5" width="4.5" height="3.5" rx=".6"/><rect x="15" y="3.5" width="4.5" height="3.5" rx=".6"/>')
I_BOTTLES = ('<path d="M3 21V13l1.6-2.4V4h2.8v6.6L9 13v8z"/><path d="M10.5 21V12l1.5-2.2V3h0v6.8L13.5 12v9z"/>'
             '<path d="M15 21V13l1.6-2.4V4h2.8v6.6L21 13v8z"/>')
I_MARKET = '<path d="M3 9l2-5h14l2 5v2.5H3zM4.5 13.5h15V21h-15z"/>'
I_SHIP = '<path d="M2.5 14.5L5 20h14l2.5-5.5-9.5-2.5z"/><rect x="9.5" y="3.5" width="5" height="6" rx=".6"/><path d="M6 11V8.5h12V11z"/>'
I_TRUCK = '<path d="M2 6h11v9.5H2zM14 9h4.5l3 3.2v3.3H14z"/><circle cx="7" cy="17.5" r="2.2"/><circle cx="17" cy="17.5" r="2.2"/>'
I_MAP = '<path d="M9 4l6 2 5-2v14l-5 2-6-2-5 2V6z"/>'
I_CAL = ('<path d="M4 6h16v15H4z" opacity=".25"/><path d="M4 6h16v3.5H4z"/><rect x="7" y="2.5" width="2" height="5" rx="1"/>'
         '<rect x="15" y="2.5" width="2" height="5" rx="1"/><rect x="6.5" y="12" width="3" height="2.6"/>'
         '<rect x="10.5" y="12" width="3" height="2.6"/><rect x="14.5" y="12" width="3" height="2.6"/>'
         '<rect x="6.5" y="16.5" width="3" height="2.6"/><rect x="10.5" y="16.5" width="3" height="2.6"/>')
I_DROP = '<path d="M12 2s7 7.5 7 13a7 7 0 0 1-14 0c0-5.5 7-13 7-13z"/>'
I_CHART = '<rect x="3" y="14" width="4" height="7"/><rect x="9.5" y="9" width="4" height="12"/><rect x="16" y="4" width="4" height="17"/>'
I_LOOP = ('<path d="M20 12a8 8 0 0 1-13.6 5.7M4 12a8 8 0 0 1 13.6-5.7" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/>'
          '<path d="M18.6 2.8v4.4h-4.4zM5.4 21.2v-4.4h4.4z"/>')


def svg(chemins: str, taille: int = 30) -> str:
    return f'<svg viewBox="0 0 24 24" width="{taille}" height="{taille}" fill="currentColor" aria-hidden="true">{chemins}</svg>'


# (code, classe, titre court, icône, information complète affichée au survol)
ETAPES = [
    ("M1", "PLNE", "Localisation des huileries", I_PIN, "Choix des huileries à ouvrir et rattachement de chaque zone, sous contrainte de budget."),
    ("M2", "PL", "Collecte des olives", I_OLIVE, "Tonnes d'olives envoyées chaque semaine de chaque zone vers chaque huilerie ouverte."),
    ("M3", "PLM", "Production", I_FACTORY, "Olives triturées ou stockées et lignes lancées par huilerie et par semaine."),
    ("M4", "PLNE", "Personnel", I_PEOPLE, "Saisonniers et intérimaires à embaucher pour couvrir les postes des lignes lancées."),
    ("M5", "PL", "Mélange", I_BLEND, "Composition des produits extra vierge, vierge et vierge courante selon l'acidité maximale."),
    ("M6", "PLM", "Conditionnement", I_BOTTLES, "Répartition entre bouteilles, bidons et vrac, et format affecté à chaque ligne."),
    ("M7", "PL", "Marchés", I_MARKET, "Quantités vendues par marché et par semaine, selon les demandes et les contrats."),
    ("M8", "PLNE", "Ports export", I_SHIP, "Port et chemin routier retenus pour chaque pays d'export, selon la capacité des ports."),
    ("M9", "PLNE", "Tournées", I_TRUCK, "Trajet de chaque camion livrant les clients tunisiens, avec capacités et fenêtres horaires."),
]

# statut -> (libellé, fond, texte, pastille) — harmonisé avec la palette C du thème
STATUTS = {
    "optimal": ("Optimal", "#E6F2EE", "#1F634B", C["vert"]),
    "faisable": ("Faisable", "#F8EED8", "#7D5B14", C["or"]),
    "mock": ("Simulation", "#E4EFF3", "#255463", C["bleu"]),
    "infaisable": ("Infaisable", "#F7E4E0", "#8A3226", "#B84A39"),
    None: ("En attente", "#F1F3E8", C["texte_doux"], "#9AA37C"),
}


def uri(image_svg: str) -> str:
    return "data:image/svg+xml," + quote(image_svg, safe="/:=,' ")


def _logo_svg() -> str:
    """Emblème ZitFlow : couronne de deux branches d'olivier autour d'une goutte d'huile dorée."""
    cx, cy, rayon = 120, 56, 32
    feuille = "M0 0C4-6.5 11-6.5 15 0C11 6.5 4 6.5 0 0Z"

    def point(t):
        return cx + rayon * math.cos(math.radians(t)), cy + rayon * math.sin(math.radians(t))

    def tangente(t):
        return math.degrees(math.atan2(math.cos(math.radians(t)), -math.sin(math.radians(t))))

    def branche(miroir: bool) -> str:
        x_ = (lambda x: 240 - x) if miroir else (lambda x: x)
        ang = (lambda a: 180 - a) if miroir else (lambda a: a)
        (x0, y0), (x1, y1) = point(92), point(238)
        parts = [f"<path d='M{x_(x0):.1f} {y0:.1f} A{rayon} {rayon} 0 0 {0 if miroir else 1} {x_(x1):.1f} {y1:.1f}' "
                 "fill='none' stroke='#B9C770' stroke-width='1.8' stroke-linecap='round'/>"]
        for i, t in enumerate((108, 130, 152, 174, 196, 218)):
            x, y = point(t)
            for k, d in enumerate((-42, 42)):
                couleur = "#9AAE48" if (i + k) % 2 == 0 else "#7E9035"
                parts.append(f"<path d='{feuille}' fill='{couleur}' "
                             f"transform='translate({x_(x):.1f} {y:.1f}) rotate({ang(tangente(t) + d):.1f})'/>")
        x, y = point(238)
        parts.append(f"<path d='{feuille}' fill='#9AAE48' "
                     f"transform='translate({x_(x):.1f} {y:.1f}) rotate({ang(tangente(238)):.1f})'/>")
        return "".join(parts)

    return f"""<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 240 172'>
<defs><linearGradient id='g' x1='0' y1='0' x2='0' y2='1'><stop offset='0' stop-color='#F0D27A'/><stop offset='1' stop-color='#C8962E'/></linearGradient></defs>
<circle cx='120' cy='56' r='47' fill='none' stroke='#C8962E' stroke-width='2.2'/>
<circle cx='120' cy='56' r='43' fill='#4A5827' stroke='#F4F1DC' stroke-opacity='.25' stroke-width='1'/>
{branche(False)}{branche(True)}
<path d='M120 36C120 36 134 52 134 62a14 14 0 0 1-28 0C106 52 120 36 120 36Z' fill='url(#g)'/>
<path d='M113 60c0-4 2-8 5-11' stroke='#FFF6D6' stroke-opacity='.75' stroke-width='2.4' fill='none' stroke-linecap='round'/>
<text x='120' y='152' text-anchor='middle' font-family='Georgia, serif' font-weight='700' font-size='40' fill='#F4F1DC'>ZitFlow</text>
</svg>"""


LOGO = uri(_logo_svg())

HILLS = uri("""<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 300 130' preserveAspectRatio='none'>
<path d='M0 70 C60 40 120 60 180 45 C230 33 270 45 300 38 V130 H0Z' fill='#4F5C25'/>
<path d='M0 92 C70 66 140 96 210 74 C250 62 280 70 300 64 V130 H0Z' fill='#5E6E2D'/>
<path d='M0 114 C80 94 150 120 230 100 C265 92 285 98 300 94 V130 H0Z' fill='#6F8236'/>
</svg>""")


# --------------------------------------------------------------------------- #
# Navigation latérale : pages existantes, icônes crème, groupes
# --------------------------------------------------------------------------- #
N_HOME = '<path d="M12 3L2 12h3v9h5v-6h4v6h5v-9h3z"/>'
N_DOC = '<path fill-rule="evenodd" d="M6 2h8l5 5v15H6V2zm7 1.5V8h4.5L13 3.5zM8.5 12h8v1.5h-8zm0 3.5h8V17h-8z"/>'
N_LAYERS = '<path d="M12 2l10 5-10 5L2 7zM2 11.5l10 5 10-5v2.2l-10 5-10-5zM2 16.5l10 5 10-5v2.2l-10 5-10-5z"/>'
N_GRID = '<rect x="3" y="3" width="8" height="8" rx="1.2"/><rect x="13" y="3" width="8" height="8" rx="1.2"/><rect x="3" y="13" width="8" height="8" rx="1.2"/><rect x="13" y="13" width="8" height="8" rx="1.2"/>'


def icone_nav(chemins: str) -> str:
    return uri(f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='#F4F1DC'>{chemins}</svg>")


HOME_SELECTEUR = 'a[href$="/"]'

# (clé d'URL, titre dans le menu, motif de fichier dans app/pages/, icône)
PAGES_DEBUT = [("import", "Import", "*Import.py", N_DOC)]
PAGES_MODULES = [
    (f"m{i}", f"{code} {nom}", f"{i}_M{i}_*.py", N_LAYERS)
    for i, (code, nom) in enumerate(
        [("M1", "Localisation"), ("M2", "Collecte"), ("M3", "Production"), ("M4", "Personnel"),
         ("M5", "Mélange"), ("M6", "Conditionnement"), ("M7", "Marchés"), ("M8", "Ports export"),
         ("M9", "Tournées")], start=1)
]
PAGES_VUES = [
    ("carte", "Carte", "*Carte.py", I_PIN),
    ("scenarios", "Scénarios", "*Scenarios.py", I_CHART),
    ("tableau-de-bord", "Tableau de bord", "*Tableau_de_bord.py", N_GRID),
]

ICON_RULES = "\n".join(
    [f'section[data-testid="stSidebar"] a[href$="/{slug}"] {{ --ico: url("{icone_nav(ch)}"); }}'
     for slug, _, _, ch in PAGES_DEBUT + PAGES_MODULES + PAGES_VUES]
    + [f'section[data-testid="stSidebar"] {HOME_SELECTEUR} {{ --ico: url("{icone_nav(N_HOME)}"); }}']
)

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,300;9..144,400;9..144,600;9..144,700&family=Nunito+Sans:wght@400;600;700&display=swap');

html, body, [class*="css"], .stApp {{ font-family: 'Nunito Sans', system-ui, sans-serif; }}
.stApp {{ background: {C['fond']}; color: {C['texte']}; }}
.stApp :where(p, li, label, span) {{ color: {C['texte']}; }}
header[data-testid="stHeader"] {{ background: transparent; }}
#MainMenu, footer {{ visibility: hidden; }}
.block-container {{ padding-top: 1.4rem; padding-bottom: 3rem; max-width: 1240px; }}

/* ---------- Barre latérale (navigation native) ---------- */
section[data-testid="stSidebar"] {{
  background: url("{HILLS}") no-repeat bottom / 100% 130px, {C['olive_fonce']};
}}
section[data-testid="stSidebar"] > div,
section[data-testid="stSidebar"] [data-testid="stSidebarContent"] {{ background: transparent; }}
section[data-testid="stSidebar"] [data-testid="stSidebarNav"]::before {{
  content: ""; display: block; height: 168px; margin: .4rem 0 .8rem 0;
  background: url("{LOGO}") center / contain no-repeat;
  border-bottom: 1px solid rgba(244,241,220,.22);
}}
section[data-testid="stSidebar"] * {{ color: {C['creme']} !important; }}
section[data-testid="stSidebar"] a {{ border-radius: 8px; }}
section[data-testid="stSidebar"] a:hover {{ background: rgba(244,241,220,.12); }}
section[data-testid="stSidebar"] a[aria-current="page"] {{ background: #6B7A32; }}


/* ---------- Navigation latérale : icônes et séparations ---------- */
section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"] {{ display: flex; align-items: center; }}
section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"]::before {{
  content: ""; flex: none; width: 18px; height: 18px; margin-right: .65rem;
  background: var(--ico, none) center / contain no-repeat;
}}
{ICON_RULES}
section[data-testid="stSidebar"] [data-testid="stSidebarNavItems"] > div + div {{
  margin-top: .7rem; padding-top: .7rem; border-top: 1px solid rgba(244,241,220,.22);
}}
section[data-testid="stSidebar"] [data-testid="stNavSectionHeader"] {{ display: none; }}

/* ---------- En-tête ---------- */
@keyframes zf-rise {{
  from {{ opacity: 0; transform: translateY(8px); }}
  to {{ opacity: 1; transform: translateY(0); }}
}}
@keyframes zf-shimmer {{
  0%, 100% {{ background-position: 0% 50%; }}
  50% {{ background-position: 100% 50%; }}
}}
@keyframes zf-sway {{
  0%, 100% {{ transform: rotate(0deg); }}
  50% {{ transform: rotate(-1.6deg); }}
}}
.zf-hero {{
  position: relative; overflow: hidden; padding: .4rem 0 1.35rem 0;
  background: transparent; border-bottom: 1px solid {C['bord']}; min-height: 126px;
}}
.zf-hero h1 {{
  font-family: 'Fraunces', Georgia, serif; font-weight: 700; font-size: 3.4rem;
  line-height: 1; letter-spacing: -.5px; margin: 0; padding: 0; position: relative; z-index: 1;
  display: inline-block;
  background: linear-gradient(110deg, {C['olive_fonce']} 0%, {C['olive']} 42%, {C['or']} 52%, {C['olive_fonce']} 68%);
  background-size: 220% 100%;
  -webkit-background-clip: text; background-clip: text; -webkit-text-fill-color: transparent;
  animation: zf-rise .55s ease-out both, zf-shimmer 9s ease-in-out infinite;
}}
.zf-slogan {{
  font-family: 'Fraunces', Georgia, serif; font-weight: 300; font-size: 1.55rem;
  margin: .25rem 0 .65rem 0; position: relative; z-index: 1;
  animation: zf-rise .65s ease-out .08s both;
}}
.zf-hero p {{
  font-size: 1.08rem; line-height: 1.45; margin: 0; max-width: 560px; position: relative; z-index: 1;
  animation: zf-rise .7s ease-out .16s both;
}}
.zf-hero svg {{
  position: absolute; right: 0; top: 0; height: 100%; width: auto;
  transform-origin: 95% 85%; animation: zf-sway 7s ease-in-out infinite;
}}
@media (prefers-reduced-motion: reduce) {{
  .zf-hero h1, .zf-slogan, .zf-hero p, .zf-hero svg {{ animation: none !important; }}
}}

/* ---------- Chiffres clés ---------- */
.zf-kpis {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 0; margin-top: 1.05rem; }}
.zf-kpi {{
  display: flex; align-items: center; gap: .85rem; background: transparent;
  border-right: 1px solid {C['bord']}; padding: .4rem 1.2rem;
}}
.zf-kpi:first-child {{ padding-left: 0; }}
.zf-kpi:last-child {{ border-right: 0; }}
.zf-kpi .zf-kico {{ color: var(--c); display: flex; flex-shrink: 0; }}
.zf-kpi b {{ display: block; font-family: 'Fraunces', Georgia, serif; font-size: 2rem; line-height: 1.05; }}
.zf-kpi span.zf-klab {{ font-size: .98rem; color: {C['texte_doux']}; }}

/* ---------- Titres de section ---------- */
.zf-h2 {{
  margin: 1.55rem 0 .8rem 0;
  font-family: 'Fraunces', Georgia, serif; font-size: 1.45rem; font-weight: 700;
}}

/* ---------- Chaîne ---------- */
.zf-arch {{
  background: {C['carte']}; border: 1px solid {C['bord']}; border-radius: 10px; overflow: hidden;
}}
.zf-chain {{
  display: grid; grid-template-columns: repeat(3, 1fr); gap: 0 1.5rem;
  background: {C['carte']}; padding: .4rem 1.2rem;
}}
.zf-step {{
  display: flex; align-items: center; gap: .8rem; min-height: 52px;
  background: transparent; border-bottom: 1px solid #ECEFE3; padding: .55rem .15rem;
}}
.zf-step:nth-child(n+7) {{ border-bottom: 0; }}
.zf-step .zf-ico {{ color: {C['olive_fonce']}; display: flex; width: 28px; justify-content: center; flex-shrink: 0; }}
.zf-step .zf-name {{ font-size: 1.03rem; flex: 1; }}
.zf-cls {{
  font-weight: 600; font-size: .74rem; padding: .12rem .48rem; border-radius: 4px;
  background: #F1F3E8; color: {C['texte_doux']}; white-space: nowrap; flex-shrink: 0;
}}

.zf-loops {{
  display: grid; grid-template-columns: 1fr 1fr; background: #F2F3EB;
  border-top: 1px solid {C['bord']}; padding: .55rem 1.2rem;
}}
.zf-loop {{ display: flex; align-items: center; justify-content: center; gap: .55rem; font-size: .92rem; }}
.zf-loop + .zf-loop {{ border-left: 1px solid {C['bord']}; }}
.zf-loop .zf-lico {{ color: {C['texte_doux']}; display: flex; }}

/* ---------- Lancement et suivi ---------- */
.zf-inline {{ font-size: 1.05rem; padding-top: .2rem; white-space: nowrap; }}
.zf-duo {{ display: grid; grid-template-columns: 1fr 1fr; gap: 1.2rem; margin-top: .85rem; align-items: stretch; }}
.zf-table {{
  background: {C['carte']}; border: 1px solid {C['bord']}; border-radius: 10px;
  overflow: hidden; display: flex; flex-direction: column;
}}
.zf-row {{
  display: grid; grid-template-columns: 3.2rem 1fr auto 7.5rem; gap: .8rem; align-items: center;
  padding: .6rem 1.15rem; border-top: 1px solid #EEF1E6; font-size: .94rem;
  transition: background-color .14s ease;
}}
.zf-row:not(.zf-head):not(.zf-empty):hover {{ background-color: #FAFBF7; }}
.zf-row.zf-head {{
  background: transparent; border-top: 0; border-bottom: 1px solid {C['bord']};
  padding: .58rem 1.15rem; font-size: .76rem; font-weight: 700;
  text-transform: uppercase; letter-spacing: .05em;
}}
.zf-row.zf-empty {{ border-top: 0; flex: 1; }}
.zf-mod {{ font-weight: 700; font-size: .86rem; color: {C['texte_doux']}; letter-spacing: .02em; }}
.zf-num {{ text-align: right; font-variant-numeric: tabular-nums; font-weight: 600; }}
.zf-row.zf-head > div:last-child {{ text-align: right; }}
.zf-badge {{
  display: inline-flex; align-items: center; gap: .45rem;
  font-weight: 600; font-size: .88rem; white-space: nowrap;
}}
.zf-badge i {{ width: 7px; height: 7px; border-radius: 50%; display: inline-block; flex-shrink: 0; }}
.zf-resume {{ font-size: .92rem; margin: .55rem 0 0 0; }}

/* ---------- Composants Streamlit ---------- */
[data-testid="stSelectbox"] div:has(> input), [data-testid="stSelectbox"] div:has(> div > input) {{ background-color: {C['carte']} !important; border-color: {C['bord']}; }}
[data-testid="stSelectbox"] input, [data-testid="stSelectbox"] svg {{ color: {C['texte']} !important; fill: {C['texte']} !important; -webkit-text-fill-color: {C['texte']} !important; }}
div[data-baseweb="select"] * {{ color: {C['texte']} !important; }}
ul[role="listbox"], ul[role="listbox"] li {{ background-color: {C['carte']} !important; color: {C['texte']} !important; }}

/* ---------- Couleurs forcées : identiques avec ou sans config.toml, en mode clair ou sombre ---------- */
.stApp .zf-hero p {{ color: {C['texte']}; }}
.stApp .zf-name, .stApp .zf-inline, .stApp .zf-row {{ color: {C['texte']}; }}
.stApp .zf-klab, .stApp .zf-loop, .stApp .zf-cls, .stApp .zf-row.zf-head, .stApp .zf-mod {{ color: {C['texte_doux']}; }}
.stApp .zf-hero h1 {{ color: {C['olive_fonce']}; }}
.stApp .zf-h2 {{ color: {C['olive_fonce']}; }}
.stApp .zf-slogan {{ color: {C['olive']}; }}
.stApp .zf-kpi b {{ color: {C['olive_fonce']}; }}
.stApp .zf-resume {{ color: {C['texte_doux']}; }}

@media (max-width: 1000px) {{
  .zf-kpis, .zf-chain, .zf-loops, .zf-duo {{ grid-template-columns: 1fr; }}
  .zf-kpi {{ border-right: 0; border-bottom: 1px solid {C['bord']}; padding: .6rem 0; }}
  .zf-kpi:last-child {{ border-bottom: 0; }}
  .zf-step:nth-child(n+7) {{ border-bottom: 1px solid #ECEFE3; }}
  .zf-step:last-child {{ border-bottom: 0; }}
  .zf-loop + .zf-loop {{ border-left: 0; border-top: 1px solid {C['bord']}; margin-top: .45rem; padding-top: .45rem; }}
  .zf-hero h1 {{ font-size: 2rem; }}
  .zf-hero svg {{ opacity: .35; }}
}}
</style>
"""


def html(contenu: str) -> None:
    """Affiche du HTML sans que Markdown le prenne pour du code (indentation, lignes vides)."""
    st.markdown("\n".join(l.strip() for l in contenu.splitlines() if l.strip()), unsafe_allow_html=True)


# --------------------------------------------------------------------------- #
# Lecture des données
# --------------------------------------------------------------------------- #
@st.cache_data(show_spinner=False)
def lire_indicateurs_campagne() -> tuple[int | None, int | None, float | None]:
    """(nb zones, nb semaines, apport total en t) lus via common.io.read_data() avec repli propre."""
    nb_zones: int | None = None
    apport: float | None = None
    nb_semaines: int | None = None
    try:
        zones = read_data("zones.csv")
        nb_zones = len(zones)
        apport = float(zones["apport_t"].sum())
    except Exception:
        pass
    try:
        recolte = read_data("recolte.csv")
        nb_semaines = int(recolte["semaine"].nunique())
    except Exception:
        pass
    return nb_zones, nb_semaines, apport


@st.cache_data(show_spinner=False)
def image_hero() -> tuple[str, float] | None:
    """Photo du bandeau (assets/olive_hero.png) : (data URI, ratio largeur/hauteur), ou None."""
    for dossier in (ROOT / "assets", Path(__file__).resolve().parent / "assets"):
        for nom in ("olive_hero.png", "olive_hero.jpg", "olive_hero.jpeg", "olive_hero.webp"):
            chemin = dossier / nom
            if not chemin.is_file():
                continue
            try:
                from PIL import Image

                img = Image.open(chemin).convert("RGB")
                ratio = img.width / img.height
                if img.width > 1800:
                    img = img.resize((1800, round(img.height * 1800 / img.width)))
                tampon = io.BytesIO()
                img.save(tampon, "JPEG", quality=85, optimize=True)
                return "data:image/jpeg;base64," + base64.b64encode(tampon.getvalue()).decode(), ratio
            except Exception:
                mime = mimetypes.guess_type(chemin.name)[0] or "image/png"
                return f"data:{mime};base64," + base64.b64encode(chemin.read_bytes()).decode(), 2.1
    return None


def lister_scenarios() -> list[str]:
    noms = ["reference"]
    try:
        brut = json.loads((ROOT / "orchestrator" / "scenarios.json").read_text(encoding="utf-8"))
        if isinstance(brut, dict):
            brut = brut["scenarios"] if isinstance(brut.get("scenarios"), list) else list(brut.keys())
        for item in brut:
            nom = item if isinstance(item, str) else (item.get("id") or item.get("nom") or item.get("name"))
            if nom and str(nom) not in noms:
                noms.append(str(nom))
    except Exception:
        pass
    return noms


def lire_metrics(scenario: str, numero: int) -> dict | None:
    """metrics.json du module : outputs/<scenario>/m<N>_*/ d'abord, mocks/m<N>_*/ en secours.

    Un résultat venant de mocks/ est toujours présenté avec le statut « mock ».
    """
    for dossier, est_mock in ((ROOT / "outputs" / scenario, False), (ROOT / "mocks", True)):
        for fichier in sorted(dossier.glob(f"m{numero}_*/metrics.json")):
            try:
                m = json.loads(fichier.read_text(encoding="utf-8"))
            except Exception:
                m = {"statut": "infaisable"}
            return {**m, "statut": "mock"} if est_mock else m
    return None


def fmt_nombre(valeur) -> str:
    try:
        return f"{float(valeur):,.0f}".replace(",", "\u202f")
    except Exception:
        return "n/d"


def tableau(indices: list[int], resultats: list, total_lignes: int) -> str:
    """Un tableau Module / Description / Statut / Objectif (DT) pour les modules demandés."""
    lignes = ['<div class="zf-table"><div class="zf-row zf-head">'
              "<div>Module</div><div>Description</div><div>Statut</div><div>Objectif (DT)</div></div>"]
    for i in indices:
        code, _, titre, _, _ = ETAPES[i]
        m = resultats[i]
        libelle, _, texte, point = STATUTS.get(m.get("statut") if m else None, STATUTS[None])
        objectif = fmt_nombre(m["objectif"]) if m and m.get("objectif") is not None else "—"
        lignes.append(
            f'<div class="zf-row"><div class="zf-mod">{code}</div><div>{titre}</div>'
            f'<div><span class="zf-badge" style="color:{texte}">'
            f'<i style="background:{point}"></i>{libelle}</span></div>'
            f'<div class="zf-num">{objectif}</div></div>'
        )
    if len(indices) < total_lignes:
        lignes.append('<div class="zf-row zf-empty" aria-hidden="true"></div>')
    lignes.append("</div>")
    return "".join(lignes)


# --------------------------------------------------------------------------- #
# Page
# --------------------------------------------------------------------------- #
st.markdown(CSS, unsafe_allow_html=True)
st.session_state.setdefault("scenario", "reference")


def accueil() -> None:
    """Page d'accueil : présentation, lancement de la chaîne et état des 9 modèles."""
    # Photo de fond du bandeau : dégradé crème à gauche pour la lisibilité du texte
    photo = image_hero()
    if photo:
        fond, ratio = photo
        st.markdown(
            f"""<style>
.zf-hero {{
  min-height: 290px; padding: 1.8rem 2.3rem; border: 1px solid {C['bord']}; border-radius: 12px;
  background: {C['fond']}; display: flex; flex-direction: column; justify-content: center;
}}
/* Photo en proportions réelles, agrandie et estompée très progressivement vers la gauche (aucune coupure) */
.zf-hero::after {{
  content: ""; position: absolute; top: 0; right: 0; height: 100%; aspect-ratio: {ratio:.4f}; z-index: 0;
  background: url("{fond}") center / 100% 100% no-repeat;
  transform: scale(1.03); transform-origin: right center;
  -webkit-mask-image: linear-gradient(90deg, transparent 0%, rgba(0,0,0,.06) 10%, rgba(0,0,0,.2) 22%,
    rgba(0,0,0,.45) 36%, rgba(0,0,0,.72) 50%, rgba(0,0,0,.92) 64%, #000 78%);
  mask-image: linear-gradient(90deg, transparent 0%, rgba(0,0,0,.06) 10%, rgba(0,0,0,.2) 22%,
    rgba(0,0,0,.45) 36%, rgba(0,0,0,.72) 50%, rgba(0,0,0,.92) 64%, #000 78%);
}}
.zf-hero svg {{ display: none; }}
.zf-slogan {{ font-style: italic; }}
.zf-hero p::before {{
  content: ""; display: block; width: 64px; height: 2px; margin-bottom: .75rem; background: {C['or']};
}}
@media (max-width: 1000px) {{
  .zf-hero::after {{ opacity: .4; }}
}}
</style>""",
            unsafe_allow_html=True,
        )
    st.markdown(
        f"""<style>
.st-key-btn_tout_lancer button {{
  width: 100%; background: linear-gradient(180deg, {C['olive']}, {C['olive_fonce']}); border: 0;
  border-radius: 10px; padding: .6rem 1.4rem; font-weight: 700; font-size: 1.05rem;
}}
.st-key-btn_tout_lancer button:hover {{ background: {C['olive_fonce']}; }}
.st-key-btn_tout_lancer button:focus-visible {{ outline: 3px solid {C['or']}; }}
.st-key-btn_tout_lancer button, .st-key-btn_tout_lancer button p {{ color: {C['creme']}; }}
.st-key-btn_tout_lancer button p::before {{
  content: ""; display: inline-block; margin-right: .7rem; vertical-align: -1px;
  border-left: 12px solid {C['creme']}; border-top: 7px solid transparent; border-bottom: 7px solid transparent;
}}
</style>""",
        unsafe_allow_html=True,
    )
    # ---- En-tête ---------------------------------------------------------------
    html("""
    <div class="zf-hero">
      <h1>ZitFlow</h1>
      <div class="zf-slogan">De l'oliveraie au client</div>
      <p>Pilotez la campagne oléicole tunisienne 2026/2027<br>avec une vision intégrée et des décisions éclairées.</p>
      <svg viewBox="0 0 470 150" preserveAspectRatio="xMaxYMid meet" aria-hidden="true">
        <path d="M470 128 C390 112 300 78 215 22" stroke="#6B5A2A" stroke-width="4" fill="none" stroke-linecap="round"/>
        <g fill="#4B5A22">
          <g transform="translate(300 96) rotate(-150)"><path d="M0 0C12-11 44-11 62 0C44 11 12 11 0 0Z"/></g>
          <g transform="translate(250 66) rotate(-165)"><path d="M0 0C12-11 44-11 62 0C44 11 12 11 0 0Z"/></g>
          <g transform="translate(222 34) rotate(-130)"><path d="M0 0C12-11 44-11 62 0C44 11 12 11 0 0Z"/></g>
        </g>
        <g fill="#6F7F33">
          <g transform="translate(330 104) rotate(-35)"><path d="M0 0C12-11 44-11 62 0C44 11 12 11 0 0Z"/></g>
          <g transform="translate(272 74) rotate(-20)"><path d="M0 0C12-11 44-11 62 0C44 11 12 11 0 0Z"/></g>
          <g transform="translate(400 120) rotate(-30)"><path d="M0 0C12-11 44-11 62 0C44 11 12 11 0 0Z"/></g>
          <g transform="translate(236 40) rotate(-10)"><path d="M0 0C12-11 44-11 62 0C44 11 12 11 0 0Z"/></g>
        </g>
        <ellipse cx="352" cy="96" rx="15" ry="20" transform="rotate(-20 352 96)" fill="#C9A227"/>
        <ellipse cx="347" cy="89" rx="4" ry="7" transform="rotate(-20 347 89)" fill="#E6CC6A"/>
        <ellipse cx="412" cy="122" rx="14" ry="19" transform="rotate(-25 412 122)" fill="#B98F1F"/>
        <ellipse cx="288" cy="58" rx="13" ry="18" transform="rotate(-25 288 58)" fill="#C9A227"/>
      </svg>
    </div>
    """)

    nb_zones, nb_semaines, apport = lire_indicateurs_campagne()
    apport_txt = f"{apport:,.0f} t".replace(",", "\u202f") if apport else "n/d"
    kpis = [
        (C["olive"], I_MAP, nb_zones or 12, "Gouvernorats"),
        (C["or"], I_CAL, nb_semaines or 6, "Semaines de pointe"),
        (C["bleu"], I_DROP, apport_txt, "d'olives"),
        (C["vert"], I_CHART, len(ETAPES), "Modèles liés"),
    ]
    html('<div class="zf-kpis">' + "".join(
        f'<div class="zf-kpi" style="--c:{c}"><span class="zf-kico">{svg(ico, 28)}</span>'
        f'<div><b>{val}</b><span class="zf-klab">{lab}</span></div></div>'
        for c, ico, val, lab in kpis
    ) + "</div>")

    # ---- Architecture ----------------------------------------------------------
    html('<div class="zf-h2">Architecture de la chaîne</div>')
    cartes = "".join(
        f'<div class="zf-step" title="{info}"><span class="zf-ico">{svg(ico, 22)}</span>'
        f'<span class="zf-name">{titre}</span>'
        f'<span class="zf-cls zf-{classe.lower()}">{code} · {classe}</span></div>'
        for code, classe, titre, ico, info in ETAPES
    )
    html(f"""
    <div class="zf-arch">
      <div class="zf-chain">{cartes}</div>
      <div class="zf-loops">
        <div class="zf-loop" title="Si un contrat minimum n'est pas honoré (manque_t &gt; 0), le budget d'ouverture augmente de 10 % et la chaîne est relancée (3 fois au maximum).">
          <span class="zf-lico">{svg(I_LOOP, 20)}</span>Rétroaction M7 → M1 · hausse du budget de 10 %</div>
        <div class="zf-loop" title="Si des postes ne sont pas couverts, le nombre maximal de lignes autorisées dans M3 est réduit (3 fois au maximum).">
          <span class="zf-lico">{svg(I_LOOP, 20)}</span>Rétroaction M4 → M3 · réduction des lignes actives</div>
      </div>
    </div>
    """)

    # ---- Lancement et suivi ----------------------------------------------------
    html('<div class="zf-h2">Lancement et suivi</div>')
    c_lib, c_choix, c_btn, _ = st.columns([0.9, 2.4, 1.8, 5], vertical_alignment="center")
    with c_lib:
        html('<div class="zf-inline">Scénario :</div>')
    with c_choix:
        scenarios = lister_scenarios()
        actuel = st.session_state["scenario"]
        choix = st.selectbox(
            "Scénario",
            scenarios,
            index=scenarios.index(actuel) if actuel in scenarios else 0,
            label_visibility="collapsed",
            help="« reference » correspond à la situation normale de la campagne.",
        )
        st.session_state["scenario"] = choix
    with c_btn:
        lancer = st.button("Tout lancer", key="btn_tout_lancer")

    if lancer:
        try:
            from orchestrator.run_all import run_chain

            with st.spinner("Résolution des modèles en cours…"):
                run_chain(choix)
            st.success(f"Chaîne terminée pour le scénario « {choix} ».")
        except ImportError:
            st.warning("L'orchestrateur (orchestrator/run_all.py) n'est pas encore disponible.")
        except Exception as erreur:
            st.error(f"Le calcul s'est arrêté : {erreur}")

    scenario = st.session_state["scenario"]
    resultats = [lire_metrics(scenario, i) for i in range(1, len(ETAPES) + 1)]
    statuts = [m.get("statut") if m else None for m in resultats]
    nb_resolus = sum(s in ("optimal", "faisable") for s in statuts)
    nb_mock = sum(s == "mock" for s in statuts)
    nb_huileries = ((resultats[0] or {}).get("indicateurs") or {}).get("nb_huileries_ouvertes")

    gauche, droite = list(range(0, 5)), list(range(5, len(ETAPES)))
    html('<div class="zf-duo">' + tableau(gauche, resultats, 5) + tableau(droite, resultats, 5) + "</div>")

    resume = f"Scénario « {scenario} » : {nb_resolus} modèle(s) résolu(s), {nb_mock} en simulation, sur {len(ETAPES)}"
    if nb_huileries is not None:
        resume += f" · {nb_huileries} huilerie(s) ouverte(s)"
    html(f'<p class="zf-resume">{resume}.</p>')
    if nb_resolus + nb_mock == 0:
        st.info("Aucun résultat pour ce scénario : cliquez sur « Tout lancer » pour démarrer.")


def trouver_page(motif: str) -> Path | None:
    """Premier fichier de app/pages/ correspondant au motif (None si la page n'existe pas encore)."""
    trouves = sorted((Path(__file__).resolve().parent / "pages").glob(motif))
    return trouves[0] if trouves else None


def construire_menu() -> dict:
    """Menu en 3 blocs. Seules les pages dont le fichier existe sont ajoutées."""
    def blocs(definitions):
        pages = []
        for slug, titre, motif, _ in definitions:
            fichier = trouver_page(motif)
            if fichier is not None:
                pages.append(st.Page(fichier, title=titre, url_path=slug))
        return pages

    menu = {
        "Général": [st.Page(accueil, title="Accueil", default=True)] + blocs(PAGES_DEBUT),
        "Modules": blocs(PAGES_MODULES),
        "Vues": blocs(PAGES_VUES),
    }
    return {nom: pages for nom, pages in menu.items() if pages}


if hasattr(st, "navigation"):
    st.navigation(construire_menu(), position="sidebar").run()
else:  # Streamlit trop ancien pour st.navigation : on affiche seulement l'accueil
    accueil()