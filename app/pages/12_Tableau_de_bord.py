"""Page Tableau de bord. Responsable : Membre 4 (tâche commune 4, partie F du PDF).

(1) Lit tous les metrics.json et toutes les sorties du scénario choisi (outputs/<scenario>/).
(2) Calcule les KPI de la chaîne : coût total (M1 + M2 + M3 + M4 + M6 + M8 + M9), recette (M7), marge,
    olives perdues (t et %), taux d'utilisation des huileries, part d'extra vierge, contrats honorés, km.
(3) Les affiche en chiffres et en graphiques Plotly.
(4) Bouton « Exporter en Excel » : un onglet par fichier de sortie (pandas.ExcelWriter, openpyxl).

Coût total : on additionne les COÛTS RÉELS de chaque module, pas leurs objectifs, car
  - l'objectif de M3 est négatif (coût − valeur de l'huile) ;
  - M2 et M6 ajoutent des pénalités fictives (olives perdues, bouteilles manquantes) : affichées à part ;
  - le transport des olives est compté par M2 (collecte réelle), pas par M1 (estimation pour l'affectation).
"""
import sys
from io import BytesIO
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import json  # noqa: E402

import pandas as pd  # noqa: E402
import plotly.graph_objects as go  # noqa: E402
import streamlit as st  # noqa: E402

from app.page_modele import (C, ROOT, a_savoir, afficher_tableau, badge_statut, encart,  # noqa: E402
                             entete_page, fmt_decimal, fmt_dt, fmt_nombre, html, lire_parametres_session,
                             pied_page, scenario_courant, section, vide)
from common.contract import MODULES  # noqa: E402  {"M1": "m1_localisation", ...}

entete_page("Tableau de bord", membre=4, module=None,
            description="Les indicateurs clés de toute la chaîne, de l'oliveraie au client, et l'export Excel.")

scenario = scenario_courant()
dossier = ROOT / "outputs" / scenario
params = lire_parametres_session()


# =========================================================================== #
# (1) Lecture : metrics.json et sorties CSV de chaque module
# =========================================================================== #
def lire_metrics(code: str) -> dict:
    chemin = dossier / MODULES[code] / "metrics.json"
    if not chemin.is_file():
        return {}
    return json.loads(chemin.read_text(encoding="utf-8"))


def lire_csv(code: str, fichier: str) -> pd.DataFrame | None:
    chemin = dossier / MODULES[code] / fichier
    return pd.read_csv(chemin) if chemin.is_file() else None


metrics = {code: lire_metrics(code) for code in MODULES}
if not any(metrics.values()):
    section("Résultats")
    vide(f"Aucun résultat pour le scénario « {scenario} ». Lancez la chaîne depuis l'accueil "
         f"(ou : python -m orchestrator.run_all {scenario}).")
    pied_page()
    st.stop()


def ind(code: str, cle: str, defaut=0.0):
    """Un indicateur de metrics.json (0 s'il manque)."""
    return (metrics[code].get("indicateurs") or {}).get(cle, defaut)


def objectif(code: str) -> float:
    return float(metrics[code].get("objectif") or 0.0)


# =========================================================================== #
# (2) Calcul des KPI
# =========================================================================== #
# --- Coûts réels par module (DT) -------------------------------------------------
penalite_m6 = float(params["penalite_format_manque_dt_t"]) * float(ind("M6", "manque_total_t"))
couts = pd.DataFrame([
    ("M1", "Ouverture des huileries", float(ind("M1", "cout_fixe_dt")), "coûts fixes d'ouverture"),
    ("M2", "Collecte des olives", float(ind("M2", "cout_transport_dt")), "transport des olives"),
    ("M3", "Production", float(ind("M3", "cout_production_dt")), "lancement des lignes, trituration, stockage"),
    ("M4", "Personnel", float(ind("M4", "cout_salarial_dt")), "saisonniers et intérimaires"),
    ("M6", "Conditionnement", objectif("M6") - penalite_m6, "emballage et changements de format (objectif − pénalité)"),
    ("M8", "Export par les ports", objectif("M8"), "transport jusqu'aux ports"),
    ("M9", "Tournées de livraison", objectif("M9"), "kilomètres des camions"),
], columns=["module", "etape", "cout_dt", "contenu"])
couts["statut"] = couts["module"].map(lambda c: metrics[c].get("statut"))

penalites = pd.DataFrame([
    ("M2", "Olives perdues", float(ind("M2", "cout_penalites_dt"))),
    ("M4", "Postes vides", float(ind("M4", "penalite_postes_vides_dt"))),
    ("M6", "Bouteilles manquantes", penalite_m6),
], columns=["module", "nature", "penalite_dt"])

cout_total = float(couts["cout_dt"].sum())
recette = float(ind("M7", "recette_dt"))
marge = recette - cout_total

# --- Olives, huile, ventes ------------------------------------------------------
olives_perdues_t = float(ind("M2", "olives_perdues_t"))
olives_perdues_pct = float(ind("M2", "olives_perdues_pct"))
part_ev = float(ind("M5", "part_EV_pct"))
contrats_ok, contrats_tot = int(ind("M7", "contrats_honores", 0)), int(ind("M7", "contrats_total", 0))
km = float(ind("M9", "km"))

# --- Taux d'utilisation des huileries = olives reçues / capacité sur l'horizon ----
collecte = lire_csv("M2", "collecte.csv")
huileries = lire_csv("M1", "huileries_ouvertes.csv")
utilisation = None
if collecte is not None and huileries is not None and not collecte.empty:
    nb_sem = collecte["semaine"].nunique()
    recu = collecte.groupby("id_site", as_index=False)["olives_t"].sum()
    utilisation = huileries.merge(recu, on="id_site", how="left").fillna({"olives_t": 0.0})
    utilisation["capacite_t"] = utilisation["capacite_t_jour"] * float(params["jours_semaine"]) * nb_sem
    utilisation["taux_pct"] = 100 * utilisation["olives_t"] / utilisation["capacite_t"]
    utilisation["huilerie"] = utilisation["id_site"] + " " + utilisation["ville"]
taux_moyen = (None if utilisation is None
              else 100 * utilisation["olives_t"].sum() / utilisation["capacite_t"].sum())

# =========================================================================== #
# (3) Affichage
# =========================================================================== #
mocks = [c for c, m in metrics.items() if m.get("statut") == "mock"]
absents = [c for c, m in metrics.items() if not m]
if mocks or absents:
    detail = []
    if mocks:
        detail.append(f"{', '.join(mocks)} : données de simulation (mock), module pas encore terminé")
    if absents:
        detail.append(f"{', '.join(absents)} : pas de résultat")
    encart("Attention : " + " ; ".join(detail) + ". Les KPI qui en dépendent sont provisoires.", "attention")


def tuile(libelle: str, valeur: str, detail: str, couleur: str) -> str:
    return (f'<div style="background:{C["carte"]};border:1px solid {C["bord"]};border-top:4px solid {couleur};'
            f'border-radius:10px;padding:14px 16px">'
            f'<div style="color:{C["texte_doux"]};font-size:.9rem">{libelle}</div>'
            f'<div style="font-family:Georgia,serif;font-size:1.45rem;font-weight:700;color:{C["olive_fonce"]};'
            f'margin:2px 0;white-space:nowrap">{valeur}</div>'
            f'<div style="color:{C["texte_doux"]};font-size:.82rem">{detail}</div></div>')


def grille(tuiles: list[str], colonnes: int = 4) -> None:
    html(f'<div style="display:grid;grid-template-columns:repeat({colonnes},minmax(0,1fr));gap:12px;'
         f'margin:8px 0 16px">{"".join(tuiles)}</div>')


section("L'argent", "Toute la campagne : 6 semaines de récolte.")
grille([
    tuile("Recette des ventes (M7)", fmt_dt(recette), f"{fmt_nombre(ind('M7', 'volume_vendu_t'))} t d'huile vendues",
          C["vert"]),
    tuile("Coût total de la chaîne", fmt_dt(cout_total), "M1 + M2 + M3 + M4 + M6 + M8 + M9, coûts réels", C["rouge"]),
    tuile("Marge", fmt_dt(marge), f"{fmt_decimal(100 * marge / recette, 1)} % de la recette" if recette else "",
          C["olive"]),
    tuile("Pénalités (coûts fictifs)", fmt_dt(penalites["penalite_dt"].sum()), "hors coût total : voir le détail",
          C["gris"]),
], colonnes=4)

section("Les opérations")
grille([
    tuile("Olives perdues (M2)", f"{fmt_nombre(olives_perdues_t)} t", f"{fmt_decimal(olives_perdues_pct)} % de la récolte",
          C["rouge"]),
    tuile("Utilisation des huileries", "n/d" if taux_moyen is None else f"{fmt_decimal(taux_moyen, 1)} %",
          "olives reçues / capacité sur l'horizon", C["or"]),
    tuile("Part d'extra vierge (M5)", f"{fmt_decimal(part_ev, 1)} %", "du volume de produits finis", C["olive"]),
    tuile("Contrats honorés (M7)", f"{contrats_ok} / {contrats_tot}", "marché × semaine", C["vert"]),
    tuile("Kilomètres parcourus (M9)", f"{fmt_nombre(km)} km", f"{int(ind('M9', 'nb_camions', 0))} camion(s)", C["bleu"]),
    tuile("Huile produite (M3)", f"{fmt_nombre(ind('M3', 'huile_totale_t'))} t",
          f"{int(ind('M3', 'lignes_lancees_total', 0))} lignes lancées", C["olive_fonce"]),
    tuile("Saisonniers embauchés (M4)", f"{int(ind('M4', 'saisonniers_total', 0))}",
          f"{int(ind('M4', 'postes_non_couverts_total', 0))} poste(s) vide(s)", C["vert"]),
    tuile("Huileries ouvertes (M1)", f"{int(ind('M1', 'nb_huileries_ouvertes', 0))}",
          f"coûts fixes {fmt_dt(ind('M1', 'cout_fixe_dt'))}", C["or"]),
], colonnes=4)

onglet_couts, onglet_ops, onglet_chaine = st.tabs(["Coûts", "Huileries, huile et ventes", "État de la chaîne"])

with onglet_couts:
    g1, g2 = st.columns([3, 2])
    with g1:
        section("Coût par étape", "Coûts réels, en DT, du plus grand au plus petit.")
        d = couts.sort_values("cout_dt")
        fig = go.Figure(go.Bar(x=d["cout_dt"], y=d["module"] + " " + d["etape"], orientation="h",
                               marker_color=[C["bleu"] if s == "mock" else C["olive"] for s in d["statut"]],
                               text=[fmt_dt(v) for v in d["cout_dt"]], textposition="outside"))
        fig.update_layout(height=380, margin=dict(t=10, b=10, r=20), xaxis_title="DT",
                          xaxis_range=[0, 1.3 * float(d["cout_dt"].max() or 1)])
        st.plotly_chart(fig, width="stretch")
        st.caption("En bleu : module encore en simulation (mock).")
    with g2:
        section("Où va l'argent", "Part de chaque étape dans le coût total.")
        fig = go.Figure(go.Pie(labels=couts["module"] + " " + couts["etape"], values=couts["cout_dt"], hole=.55,
                               # même ordre que `couts` : M1, M2, M3, M4, M6, M8 (bleu = mock), M9
                               marker_colors=[C["olive"], C["or"], C["olive_fonce"], C["vert"], C["creme_doux"],
                                              C["bleu"], C["rouge"]], sort=False))
        fig.update_layout(height=380, margin=dict(t=10, b=10), showlegend=True,
                          legend=dict(orientation="h", y=-0.1))
        st.plotly_chart(fig, width="stretch")

    section("Détail du coût total")
    afficher_tableau(couts.rename(columns={"module": "Module", "etape": "Étape", "cout_dt": "Coût (DT)",
                                           "contenu": "Ce qui est compté", "statut": "Statut"}),
                     formats={"Coût (DT)": "%.0f"})
    section("Pénalités (coûts fictifs)", "Elles guident les modèles mais ne sont pas payées : hors coût total.")
    afficher_tableau(penalites.rename(columns={"module": "Module", "nature": "Nature",
                                               "penalite_dt": "Pénalité (DT)"}),
                     formats={"Pénalité (DT)": "%.0f"})
    a_savoir("On n'additionne pas les objectifs des modules : celui de M3 est négatif (il déduit la valeur de "
             "l'huile), ceux de M2 et M6 contiennent des pénalités fictives, et M1 estime un transport que M2 "
             "calcule pour de vrai. On additionne donc les coûts réels de chaque étape.",
             titre="Comment le coût total est calculé")

with onglet_ops:
    g1, g2 = st.columns(2)
    with g1:
        section("Utilisation des huileries", "Olives reçues sur la capacité de l'horizon.")
        if utilisation is None:
            vide("Il manque collecte.csv (M2) ou huileries_ouvertes.csv (M1).")
        else:
            fig = go.Figure(go.Bar(x=utilisation["huilerie"], y=utilisation["taux_pct"], marker_color=C["or"],
                                   text=[f"{fmt_decimal(v, 1)} %" for v in utilisation["taux_pct"]],
                                   textposition="outside"))
            fig.update_layout(height=340, margin=dict(t=20, b=10), yaxis_title="%", yaxis_range=[0, 110])
            st.plotly_chart(fig, width="stretch")
    with g2:
        section("Huile produite par qualité (M3)", "En tonnes, sur les 6 semaines.")
        q = {"Q1": ind("M3", "huile_Q1_t"), "Q2": ind("M3", "huile_Q2_t"), "Q3": ind("M3", "huile_Q3_t")}
        fig = go.Figure(go.Pie(labels=list(q), values=list(q.values()), hole=.55,
                               marker_colors=[C["olive"], C["or"], C["creme_doux"]]))
        fig.update_layout(height=340, margin=dict(t=20, b=10))
        st.plotly_chart(fig, width="stretch")

    g3, g4 = st.columns(2)
    with g3:
        section("Produits finis (M5)", "Extra vierge, vierge et vierge courante, en tonnes.")
        produits = {"Extra vierge (EV)": ind("M5", "volume_EV_t"), "Vierge (V)": ind("M5", "volume_V_t"),
                    "Vierge courante (VC)": ind("M5", "volume_VC_t")}
        fig = go.Figure(go.Bar(x=list(produits), y=list(produits.values()),
                               marker_color=[C["olive"], C["or"], C["creme_doux"]],
                               text=[f"{fmt_nombre(v)} t" for v in produits.values()], textposition="outside"))
        fig.update_layout(height=340, margin=dict(t=20, b=10), yaxis_title="t")
        st.plotly_chart(fig, width="stretch")
    with g4:
        section("Ventes par marché (M7)", "En tonnes, sur les 6 semaines.")
        ventes = ind("M7", "ventes_par_marche_t", {}) or {}
        if ventes:
            v = pd.Series(ventes).sort_values(ascending=False)
            fig = go.Figure(go.Bar(x=v.index, y=v.values, marker_color=C["vert"],
                                   text=[f"{fmt_nombre(x)} t" for x in v.values], textposition="outside"))
            fig.update_layout(height=340, margin=dict(t=20, b=10), yaxis_title="t")
            st.plotly_chart(fig, width="stretch")
        else:
            vide("Pas de ventes pour ce scénario.")

with onglet_chaine:
    section("Statut de chaque module", "Lu dans les metrics.json du scénario.")
    lignes = "".join(
        f'<tr><td style="padding:6px 10px"><b>{code}</b></td>'
        f'<td style="padding:6px 10px">{badge_statut(m.get("statut"))}</td>'
        f'<td style="padding:6px 10px;text-align:right">{"—" if m.get("objectif") is None else fmt_nombre(m["objectif"])}</td>'
        f'<td style="padding:6px 10px;text-align:right">{"—" if not m else fmt_decimal(m.get("temps_resolution_s", 0))} s</td>'
        f'<td style="padding:6px 10px;text-align:right">{m.get("nb_variables", "—")} / {m.get("nb_contraintes", "—")}</td></tr>'
        for code, m in metrics.items())
    html(f'<table style="width:100%;border-collapse:collapse;background:{C["carte"]};border:1px solid {C["bord"]};'
         f'border-radius:10px"><thead><tr style="color:{C["texte_doux"]};text-align:left">'
         f'<th style="padding:8px 10px">Module</th><th style="padding:8px 10px">Statut</th>'
         f'<th style="padding:8px 10px;text-align:right">Objectif</th>'
         f'<th style="padding:8px 10px;text-align:right">Temps</th>'
         f'<th style="padding:8px 10px;text-align:right">Variables / contraintes</th></tr></thead>'
         f'<tbody>{lignes}</tbody></table>')
    st.caption("L'objectif de chaque module a son propre sens (coût, ou valeur à maximiser) : "
               "il ne s'additionne pas d'un module à l'autre.")


# =========================================================================== #
# (4) Export Excel : un onglet par fichier de sortie, plus les KPI et les statuts
# =========================================================================== #
def classeur_excel() -> bytes:
    kpi = pd.DataFrame([
        ("Recette des ventes (DT)", recette),
        ("Coût total de la chaîne (DT, coûts réels)", cout_total),
        ("Marge (DT)", marge),
        ("Pénalités, coûts fictifs (DT)", float(penalites["penalite_dt"].sum())),
        ("Olives perdues (t)", olives_perdues_t),
        ("Olives perdues (%)", olives_perdues_pct),
        ("Utilisation des huileries (%)", taux_moyen),
        ("Part d'extra vierge (%)", part_ev),
        ("Contrats honorés", f"{contrats_ok} / {contrats_tot}"),
        ("Kilomètres parcourus", km),
    ], columns=["Indicateur", "Valeur"])
    kpi["Valeur"] = kpi["Valeur"].map(lambda v: round(v, 2) if isinstance(v, float) else v)
    statuts = pd.DataFrame([{"module": c, "statut": m.get("statut"), "objectif": m.get("objectif"),
                             "temps_resolution_s": m.get("temps_resolution_s"),
                             "nb_variables": m.get("nb_variables"), "nb_contraintes": m.get("nb_contraintes")}
                            for c, m in metrics.items()])
    tampon = BytesIO()
    with pd.ExcelWriter(tampon, engine="openpyxl") as excel:
        kpi.to_excel(excel, sheet_name="KPI", index=False)
        couts.to_excel(excel, sheet_name="Couts", index=False)
        penalites.to_excel(excel, sheet_name="Penalites", index=False)
        statuts.to_excel(excel, sheet_name="Statuts", index=False)
        for code, nom_dossier in MODULES.items():
            for chemin in sorted((dossier / nom_dossier).glob("*.csv")):
                onglet = f"{code} {chemin.stem}"[:31]            # Excel : 31 caractères au plus
                pd.read_csv(chemin).to_excel(excel, sheet_name=onglet, index=False)
        for feuille in excel.sheets.values():                    # colonnes assez larges pour être lues
            for colonne in feuille.columns:
                largeur = max(len(str(c.value or "")) for c in colonne)
                feuille.column_dimensions[colonne[0].column_letter].width = min(max(10, largeur + 2), 60)
    return tampon.getvalue()


section("Export", "Un fichier Excel : KPI, coûts, statuts, puis un onglet par fichier de sortie.")
st.download_button("Exporter en Excel", data=classeur_excel(), file_name=f"zitflow_{scenario}.xlsx",
                   mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                   key="zp-export-excel", type="primary")

pied_page()
