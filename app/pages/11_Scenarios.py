"""Page Analyse des scénarios (tâche commune du Membre 5 – May)."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import pandas as pd  # noqa: E402
import plotly.express as px  # noqa: E402
import streamlit as st  # noqa: E402

from app.page_modele import (  # noqa: E402
    C,
    PALETTE_GRAPHIQUES,
    a_savoir,
    afficher_tableau,
    encart,
    entete_page,
    fmt_decimal,
    fmt_dt,
    fmt_nombre,
    panneau,
    pied_page,
    section,
    vide,
)
from orchestrator.scenario_engine import (  # noqa: E402
    ScenarioError,
    calculer_comparaison,
    charger_scenarios,
    executer_scenario,
    extraire_kpis,
)


def _fmt_kpi(val: float | None, unite: str) -> str:
    if val is None:
        return "N/A"
    if unite == "DT":
        return fmt_dt(val)
    if unite == "%":
        return f"{fmt_decimal(val, 2)} %"
    if unite == "km":
        return f"{fmt_decimal(val, 1)} km"
    if unite == "t":
        return f"{fmt_decimal(val, 1)} t"
    return fmt_decimal(val, 2)


def _fmt_delta_metric(diff: float | None, var_pct: float | None, unite: str) -> str | None:
    if diff is None:
        return None
    signe = "+" if diff > 0 else ""
    if unite == "DT":
        txt_diff = f"{signe}{fmt_nombre(diff)} DT"
    elif unite == "%":
        txt_diff = f"{signe}{fmt_decimal(diff, 2)} pts"
    else:
        txt_diff = f"{signe}{fmt_decimal(diff, 1)} {unite}"
    if var_pct is not None:
        s_pct = "+" if var_pct > 0 else ""
        return f"{txt_diff} ({s_pct}{fmt_decimal(var_pct, 1)} %)"
    return txt_diff


def _tracer_barre_kpi(
    df_multi: pd.DataFrame,
    colonne: str,
    titre: str,
    libelle_y: str,
    couleur_idx: int = 0,
) -> None:
    sous = df_multi.dropna(subset=[colonne])
    if sous.empty:
        encart(f"Graphique « {titre} » indisponible : aucune donnée réelle pour cet indicateur.", "attention")
        return
    fig = px.bar(
        sous,
        x="Scénario",
        y=colonne,
        color="Scénario",
        title=titre,
        color_discrete_sequence=PALETTE_GRAPHIQUES[couleur_idx:] + PALETTE_GRAPHIQUES[:couleur_idx],
        labels={"Scénario": "Scénario", colonne: libelle_y},
        text_auto=".2s",
    )
    fig.update_layout(showlegend=False, margin=dict(t=48, b=30, l=20, r=20), height=340)
    st.plotly_chart(fig, use_container_width=True)


# ---------------------------------------------------------------------------
# A. En-tête et présentation
# ---------------------------------------------------------------------------
entete_page(
    "Analyse des scénarios",
    membre=5,
    module=None,
    surtitre="Moteur de scénarios · S0 à S8",
    description=(
        "Simulez les huit perturbations prévues pour la campagne oléicole 2026/2027 "
        "et comparez leurs indicateurs à ceux du scénario de référence S0."
    ),
)

try:
    scenarios = charger_scenarios()
except ScenarioError as exc:
    encart(f"Impossible de charger la configuration des scénarios : {exc}", "erreur")
    pied_page()
    st.stop()

par_id = {sc["id"]: sc for sc in scenarios}
sc_ref = par_id.get("S0")

section("Présentation des scénarios", "S0 sert de référence ; S1 à S8 appliquent chacun une perturbation isolée.")
if sc_ref:
    a_savoir(
        f"{sc_ref['id']} – {sc_ref['nom']} : {sc_ref['description']}",
        titre="Scénario de référence",
    )

with st.expander("Voir le catalogue complet des scénarios (S0 à S8)", expanded=False):
    df_catalogue = pd.DataFrame(
        [
            {
                "ID": sc["id"],
                "Nom": sc["nom"],
                "Description": sc["description"],
                "Fichiers modifiés": ", ".join(sc["fichier_concerne"]) or "Aucun (données originales)",
                "Paramètres": ", ".join(sc["parametres_modifies"]) or "Aucun",
                "Modules impactés": ", ".join(sc["modules_impactes"]),
            }
            for sc in scenarios
        ]
    )
    afficher_tableau(df_catalogue, hauteur=355)

# ---------------------------------------------------------------------------
# B. Sélection et détail d'un scénario + C. Lancement
# ---------------------------------------------------------------------------
section("Sélection et exécution", "Choisissez un scénario, consultez ses modifications puis exécutez la chaîne.")

ids_disponibles = [sc["id"] for sc in scenarios]
defaut_idx = ids_disponibles.index("S1") if "S1" in ids_disponibles else 0

with panneau(cle="sc_select"):
    col_sel, col_btns = st.columns([2, 2], vertical_alignment="bottom")
    with col_sel:
        sc_choisi_id = st.selectbox(
            "Scénario à analyser",
            ids_disponibles,
            index=defaut_idx,
            format_func=lambda sid: f"{sid} – {par_id[sid]['nom']}",
            key="sc_principal",
        )
    sc_choisi = par_id[sc_choisi_id]

    with col_btns:
        b1, b2 = st.columns(2)
        with b1:
            lancer_sc = st.button(
                "Exécuter le scénario",
                key="zp-btn-sc-run",
                use_container_width=True,
            )
        with b2:
            lancer_s0 = st.button(
                "Exécuter S0 (Référence)",
                key="zp-dl-sc-s0",
                use_container_width=True,
            )

    c_desc, c_meta = st.columns([3, 2])
    with c_desc:
        st.markdown(f"**{sc_choisi['id']} – {sc_choisi['nom']}**")
        st.write(sc_choisi["description"])
        if sc_choisi["modifications"]:
            st.markdown("**Modifications appliquées sur une copie isolée des données :**")
            for mod in sc_choisi["modifications"]:
                filtre_txt = ""
                if mod.get("filtre"):
                    filtre_txt = f" (où `{mod['filtre']['colonne']}` ∈ {mod['filtre']['valeurs']})"
                op_txt = "×" if mod["operation"] == "multiply" else "="
                st.markdown(f"- `{mod['fichier']}` → `{mod['parametre']}` {op_txt} `{mod['valeur']}`{filtre_txt}")
        else:
            st.markdown("Aucune modification : utilise directement les données de référence.")

    with c_meta:
        st.markdown(f"**Modules impactés :** {', '.join(sc_choisi['modules_impactes'])}")
        st.markdown("**Effets attendus :**")
        for eff in sc_choisi["effets_attendus"]:
            st.markdown(f"- {eff}")

if lancer_s0:
    barre = st.progress(10, text="Préparation de S0 (Référence)…")
    try:
        bilan_s0 = executer_scenario("S0")
        barre.progress(100, text="S0 terminé.")
        st.session_state["sc_dernier_bilan_s0"] = bilan_s0
        if bilan_s0["est_complet"]:
            encart(
                f"S0 exécuté ({len(bilan_s0['modules_reels'])} module(s) réel(s), "
                f"{len(bilan_s0['modules_mock'])} mock(s)).",
                "succes",
            )
        else:
            encart(
                f"S0 exécuté avec alertes — modules en échec/infaisables : "
                f"{', '.join(bilan_s0['modules_infaisables'] + bilan_s0['modules_erreur'])}.",
                "attention",
            )
    except Exception as exc:
        barre.empty()
        encart(f"Échec de l'exécution de S0 : {exc}", "erreur")

if lancer_sc:
    barre = st.progress(10, text=f"Copie des données et application de {sc_choisi_id}…")
    try:
        bilan = executer_scenario(sc_choisi_id)
        barre.progress(100, text=f"Exécution de {sc_choisi_id} terminée.")
        st.session_state[f"sc_dernier_bilan_{sc_choisi_id}"] = bilan
        if bilan["est_complet"]:
            encart(
                f"Scénario {sc_choisi_id} ({sc_choisi['nom']}) exécuté dans outputs/{bilan['dossier']}/ "
                f"({len(bilan['modules_reels'])} module(s) réel(s), {len(bilan['modules_mock'])} mock(s)).",
                "succes",
            )
        else:
            en_echec = ", ".join(bilan["modules_infaisables"] + bilan["modules_erreur"])
            encart(
                f"Exécution partielle de {sc_choisi_id} : échec ou infaisabilité sur {en_echec}.",
                "erreur",
            )
    except Exception as exc:
        barre.empty()
        encart(f"Impossible d'exécuter le scénario {sc_choisi_id} : {exc}", "erreur")

# ---------------------------------------------------------------------------
# D. Résultats du scénario choisi et état de S0
# ---------------------------------------------------------------------------
kpis_s0 = extraire_kpis("S0")
kpis_sc = extraire_kpis(sc_choisi_id)

if not kpis_s0["existe"]:
    encart(
        "Le scénario de référence S0 n'a pas encore été exécuté dans outputs/reference/. "
        "Cliquez sur « Exécuter S0 (Référence) » ci-dessus pour activer la comparaison.",
        "attention",
    )

section(f"Résultats — {sc_choisi_id} ({sc_choisi['nom']})")
if not kpis_sc["existe"]:
    vide(
        f"Aucun résultat enregistré pour {sc_choisi_id}. "
        "Cliquez sur « Exécuter le scénario » pour lancer la chaîne M1 → M9."
    )
    pied_page()
    st.stop()

# Statut d'exécution détaillé
nb_reels = len(kpis_sc["modules_reels"])
nb_mock = len(kpis_sc["modules_mock"])
if kpis_sc["modules_infaisables"] or kpis_sc["modules_manquants"]:
    encart(
        f"Statut incomplet pour {sc_choisi_id} : "
        f"infaisable(s) = {kpis_sc['modules_infaisables'] or 'aucun'} · "
        f"manquant(s) = {kpis_sc['modules_manquants'] or 'aucun'}. "
        "Les indicateurs dépendant d'un module défaillant restent à N/A.",
        "attention",
    )
elif nb_mock > 0:
    encart(
        f"{sc_choisi_id} exécuté : {nb_reels} module(s) réel(s) ({', '.join(kpis_sc['modules_reels']) or 'aucun'}) "
        f"et {nb_mock} module(s) en mode simulation mock ({', '.join(kpis_sc['modules_mock'])}).",
        "info",
    )
else:
    encart(f"{sc_choisi_id} exécuté à 100 % avec tous les modules réels (M1 à M9).", "succes")

df_comp = calculer_comparaison(kpis_sc, kpis_s0) if kpis_s0["existe"] else calculer_comparaison(kpis_sc, {"valeurs": {}})
comp_par_cle = df_comp.set_index("cle").to_dict(orient="index")

# Cartes st.metric principales
v_sc = kpis_sc["valeurs"]
kpis_metrics = [
    ("cout_total_dt", "Coût total chaîne", "DT"),
    ("recette_totale_dt", "Recette totale", "DT"),
    ("marge_dt", "Marge nette", "DT"),
    ("olives_perdues_t", "Olives perdues", "t"),
    ("part_ev_pct", "Part d'EV", "%"),
    ("contrats_honores_pct", "Contrats honorés", "%"),
    ("utilisation_huileries_pct", "Utilisation huileries", "%"),
    ("km_parcourus", "Distance tournées", "km"),
]

ligne1 = st.columns(4)
ligne2 = st.columns(4)
for idx, (cle, titre_m, unite) in enumerate(kpis_metrics):
    col = ligne1[idx] if idx < 4 else ligne2[idx - 4]
    ligne_c = comp_par_cle[cle]
    delta_txt = (
        _fmt_delta_metric(ligne_c["difference"], ligne_c["variation_pct"], unite)
        if kpis_s0["existe"] and sc_choisi_id != "S0"
        else None
    )
    with col:
        st.metric(titre_m, _fmt_kpi(v_sc.get(cle), unite), delta=delta_txt)

# ---------------------------------------------------------------------------
# E. Tableau comparatif S0 contre scénario sélectionné
# ---------------------------------------------------------------------------
section("Comparaison avec la référence S0", "Différence = Scénario − S0 · Variation = (Différence / S0) × 100.")
if not kpis_s0["existe"]:
    encart("Tableau comparatif incomplet tant que S0 n'est pas exécuté.", "info")

df_affichable = pd.DataFrame(
    [
        {
            "KPI": r["KPI"],
            "S0 Référence": _fmt_kpi(r["S0_reference"], r["unite"]),
            f"{sc_choisi_id} – {sc_choisi['nom']}": _fmt_kpi(r["scenario"], r["unite"]),
            "Différence": (
                "N/A"
                if r["difference"] is None
                else _fmt_delta_metric(r["difference"], None, r["unite"])
            ),
            "Variation %": (
                "N/A" if r["variation_pct"] is None else f"{fmt_decimal(r['variation_pct'], 2)} %"
            ),
        }
        for r in df_comp.to_dict(orient="records")
    ]
)
afficher_tableau(df_affichable, hauteur=390)

# Statuts module par module
with st.expander(f"Détail des statuts M1 à M9 pour {sc_choisi_id}"):
    df_mod = pd.DataFrame(
        [
            {
                "Module": code,
                "Statut": (m or {}).get("statut") or "manquant",
                "Objectif": (
                    fmt_decimal(m["objectif"], 2)
                    if m and m.get("objectif") is not None
                    else "N/A"
                ),
                "Variables": (m or {}).get("nb_variables", "N/A"),
                "Contraintes": (m or {}).get("nb_contraintes", "N/A"),
            }
            for code, m in kpis_sc["metrics"].items()
        ]
    )
    afficher_tableau(df_mod, hauteur=355)

# ---------------------------------------------------------------------------
# F & G. Comparaison multi-scénarios et 6 graphiques Plotly
# ---------------------------------------------------------------------------
section(
    "Comparaison de plusieurs scénarios",
    "Sélectionnez plusieurs scénarios déjà exécutés pour comparer visuellement leurs KPI à S0.",
)
autres_ids = [sc["id"] for sc in scenarios if sc["id"] != "S0"]
deja_executes = [sid for sid in autres_ids if extraire_kpis(sid)["existe"]]
defaut_multi = [sc_choisi_id] if sc_choisi_id != "S0" else (deja_executes[:2] or ["S1"])

selection_multi = st.multiselect(
    "Scénarios à comparer à S0",
    autres_ids,
    default=[s for s in defaut_multi if s in autres_ids],
    format_func=lambda sid: f"{sid} – {par_id[sid]['nom']}",
    key="sc_multiselect",
)

ids_compares = (["S0"] if kpis_s0["existe"] else []) + [s for s in selection_multi if s != "S0"]
lignes_multi = []
for sid in ids_compares:
    k_item = kpis_s0 if sid == "S0" else extraire_kpis(sid)
    if not k_item["existe"]:
        continue
    vals = k_item["valeurs"]
    lignes_multi.append(
        {
            "Scénario": f"{sid} · {par_id[sid]['nom']}",
            "ID": sid,
            "Coût total (DT)": vals.get("cout_total_dt"),
            "Recette totale (DT)": vals.get("recette_totale_dt"),
            "Marge nette (DT)": vals.get("marge_dt"),
            "Olives perdues (t)": vals.get("olives_perdues_t"),
            "Part EV (%)": vals.get("part_ev_pct"),
            "Contrats honorés (%)": vals.get("contrats_honores_pct"),
            "Utilisation huileries (%)": vals.get("utilisation_huileries_pct"),
            "Distance tournées (km)": vals.get("km_parcourus"),
        }
    )

if not lignes_multi:
    vide("Aucun des scénarios sélectionnés n'a encore été exécuté.")
else:
    df_multi = pd.DataFrame(lignes_multi)
    afficher_tableau(
        df_multi,
        formats={
            "Coût total (DT)": "%.0f",
            "Recette totale (DT)": "%.0f",
            "Marge nette (DT)": "%.0f",
            "Olives perdues (t)": "%.1f",
            "Part EV (%)": "%.2f",
            "Contrats honorés (%)": "%.2f",
            "Utilisation huileries (%)": "%.2f",
            "Distance tournées (km)": "%.1f",
        },
        hauteur=min(360, 42 + 35 * len(df_multi)),
    )

    # 1. Coûts et recettes
    c_g1, c_g2 = st.columns(2)
    with c_g1:
        sous_cr = df_multi.dropna(subset=["Coût total (DT)", "Recette totale (DT)"], how="all")
        if sous_cr.empty:
            encart("Graphique « Coûts et recettes » indisponible.", "attention")
        else:
            df_cr = sous_cr.melt(
                id_vars=["Scénario"],
                value_vars=["Coût total (DT)", "Recette totale (DT)"],
                var_name="Indicateur",
                value_name="Montant (DT)",
            ).dropna(subset=["Montant (DT)"])
            fig_cr = px.bar(
                df_cr,
                x="Scénario",
                y="Montant (DT)",
                color="Indicateur",
                barmode="group",
                title="1. Coûts totaux et recettes par scénario",
                color_discrete_sequence=[C["rouge"], C["vert"]],
            )
            fig_cr.update_layout(margin=dict(t=48, b=30, l=20, r=20), height=340)
            st.plotly_chart(fig_cr, use_container_width=True)

    # 2. Marges
    with c_g2:
        _tracer_barre_kpi(df_multi, "Marge nette (DT)", "2. Marge nette par scénario", "Marge (DT)", couleur_idx=0)

    # 3. Olives perdues & 4. Part EV
    c_g3, c_g4 = st.columns(2)
    with c_g3:
        _tracer_barre_kpi(
            df_multi, "Olives perdues (t)", "3. Olives perdues par scénario", "Olives perdues (t)", couleur_idx=1
        )
    with c_g4:
        _tracer_barre_kpi(df_multi, "Part EV (%)", "4. Part d'huile Extra Vierge (EV)", "Part EV (%)", couleur_idx=3)

    # 5. Contrats honorés & 6. Utilisation des huileries
    c_g5, c_g6 = st.columns(2)
    with c_g5:
        _tracer_barre_kpi(
            df_multi, "Contrats honorés (%)", "5. Taux de contrats honorés", "Contrats honorés (%)", couleur_idx=2
        )
    with c_g6:
        _tracer_barre_kpi(
            df_multi,
            "Utilisation huileries (%)",
            "6. Taux d'utilisation des huileries",
            "Utilisation (%)",
            couleur_idx=4,
        )

pied_page()
