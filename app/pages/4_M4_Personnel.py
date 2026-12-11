"""Page M4 – Planning du personnel. Responsable : Membre 4.

Onglets : Résultats · Le modèle expliqué · Simulateur · Fichier personnel.csv
Les symboles du modèle (SMAG, pool, c_I, π…) sont toujours affichés avec un nom simple à côté.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import html as _html  # noqa: E402

import pandas as pd  # noqa: E402
import plotly.graph_objects as go  # noqa: E402
import streamlit as st  # noqa: E402

from app.page_modele import (C, a_savoir, afficher_tableau, bouton_resoudre, encart,  # noqa: E402
                             entete_page, fiche, fmt_decimal, fmt_dt, fmt_nombre, html,
                             kpis_indicateurs, lire_parametres_session, lire_sortie, panneau,
                             pied_page, section, telecharger_csv, vide)
from modules.m4_personnel.optimizer import lire_parametres, resoudre, run  # noqa: E402

# Couleurs fixes des 4 façons de tenir un poste (mêmes couleurs dans toute la page)
COULEURS = {"Permanents": C["olive_fonce"], "Saisonniers": C["vert"],
            "Intérimaires": C["or"], "Postes vides": C["rouge"]}

metrics = entete_page("M4 – Planning du personnel", membre=4, module="M4")

# =========================================================================== #
# 1. Paramètres (noms simples, clé de data/parametres.json inchangée)
# =========================================================================== #
section("Paramètres", "Modifiez un paramètre puis relancez le module.")
base = dict(lire_parametres_session())       # dictionnaire COMPLET : run() ne recharge pas le fichier
with panneau(cle="m4"):
    c1, c2, c3 = st.columns(3)
    with c1:
        candidats = st.number_input("Candidats saisonniers disponibles (par huilerie)", min_value=0,
                                    value=int(base["pool_saisonniers"]), step=1,
                                    help="Le « pool » : combien de saisonniers on peut embaucher au maximum.")
        permanents = st.number_input("Permanents par huilerie", min_value=0,
                                     value=int(base["permanents"]), step=1,
                                     help="Déjà sous contrat : ils ne coûtent rien de plus dans le modèle.")
    with c2:
        interim_max = st.number_input("Intérimaires disponibles à l'agence", min_value=0,
                                      value=int(base["interim_max"]), step=1)
        salaire = st.number_input("Salaire d'un saisonnier (DT/jour, SMAG)", min_value=0.0,
                                  value=float(base["smag_dt_jour"]), step=0.5, format="%.3f")
    with c3:
        cout_interim = st.number_input("Coût d'un intérimaire (DT/jour)", min_value=0.0,
                                       value=float(base["interim_dt_jour"]), step=1.0)
        penalite = st.number_input("Pénalité par poste vide (DT, coût fictif)", min_value=0.0,
                                   value=float(base["penalite_poste_non_couvert"]), step=500.0)
    params = {**base, "pool_saisonniers": candidats, "permanents": permanents, "interim_max": interim_max,
              "smag_dt_jour": salaire, "interim_dt_jour": cout_interim, "penalite_poste_non_couvert": penalite}
    bouton_resoudre(run, params, cle="m4")

p = lire_parametres(params)                   # mêmes paramètres, noms lisibles (voir optimizer.py)
par_sem_saison = p["jours"] * p["salaire_saisonnier_jour"]
par_sem_interim = p["jours"] * p["cout_interimaire_jour"]

personnel = lire_sortie("m4_personnel", "personnel.csv")
huileries = lire_sortie("m1_localisation", "huileries_ouvertes.csv")
villes = {} if huileries is None else dict(zip(huileries["id_site"], huileries["ville"]))

onglet_res, onglet_modele, onglet_simu, onglet_fichier, onglet_ligne = st.tabs(
    ["Résultats", "Le modèle expliqué", "Simulateur", "Fichier personnel.csv", "C'est quoi une ligne ?"])


# =========================================================================== #
# Petits éléments HTML de la page
# =========================================================================== #
def carte_symbole(symbole: str, nom: str, valeur: str, explication: str, couleur: str) -> str:
    return (f'<div style="background:{C["carte"]};border:1px solid {C["bord"]};border-top:4px solid {couleur};'
            f'border-radius:10px;padding:14px 16px;height:100%">'
            f'<div style="display:flex;justify-content:space-between;align-items:baseline;gap:8px">'
            f'<span style="font-family:Georgia,serif;font-size:1.35rem;font-weight:700;color:{couleur}">{symbole}</span>'
            f'<span style="font-weight:600;color:{C["texte"]}">{valeur}</span></div>'
            f'<div style="font-weight:600;color:{C["texte"]};margin-top:4px">{nom}</div>'
            f'<div style="color:{C["texte_doux"]};font-size:.9rem;margin-top:6px">{explication}</div></div>')


def grille(cartes: list[str], colonnes: int = 4) -> None:
    html(f'<div style="display:grid;grid-template-columns:repeat({colonnes},minmax(0,1fr));gap:12px;'
         f'margin:6px 0 14px">{"".join(cartes)}</div>')


def etape(numero: str, titre: str, texte: str, couleur: str, reste: str | None = None) -> str:
    badge = (f'<span style="margin-left:auto;background:{C["fond"]};border:1px solid {C["bord"]};'
             f'border-radius:999px;padding:2px 10px;font-size:.85rem;color:{C["texte"]}">{reste}</span>'
             if reste else "")
    return (f'<div style="display:flex;gap:12px;align-items:flex-start;background:{C["carte"]};'
            f'border:1px solid {C["bord"]};border-left:5px solid {couleur};border-radius:10px;'
            f'padding:10px 14px;margin:6px 0">'
            f'<span style="background:{couleur};color:#fff;border-radius:50%;min-width:28px;height:28px;'
            f'display:flex;align-items:center;justify-content:center;font-weight:700">{numero}</span>'
            f'<div><b style="color:{C["texte"]}">{titre}</b>'
            f'<div style="color:{C["texte_doux"]};font-size:.92rem">{texte}</div></div>{badge}</div>')


def fleche() -> str:
    return f'<div style="text-align:center;color:{C["gris"]};line-height:1">▼</div>'


# =========================================================================== #
# 2. Résultats
# =========================================================================== #
with onglet_res:
    if personnel is None or personnel.empty:
        vide()
    else:
        d = personnel.copy()
        d["huilerie"] = d["id_site"].map(lambda s: f"{s} {villes.get(s, '')}".strip())
        # Permanents réellement utiles : on n'en compte pas plus que le besoin
        d["Permanents"] = d[["permanents", "postes_requis"]].min(axis=1)
        d["Saisonniers"], d["Intérimaires"], d["Postes vides"] = (
            d["saisonniers"], d["interimaires"], d["postes_non_couverts"])
        d["cout_dt"] = par_sem_saison * d["saisonniers"] + par_sem_interim * d["interimaires"]

        section("Indicateurs")
        kpis_indicateurs(metrics, {
            "cout_salarial_dt": "Coût salarial sur 6 semaines (DT)",
            "cout_saisonniers_dt": "dont saisonniers (DT)",
            "cout_interimaires_dt": "dont intérimaires (DT)",
            "saisonniers_total": "Saisonniers embauchés (somme des semaines)",
            "interimaires_total": "Intérimaires embauchés (somme des semaines)",
            "postes_non_couverts_total": "Postes vides",
        })

        vides = int(d["postes_non_couverts"].sum())
        if vides > 0:
            manques = d[d["postes_non_couverts"] > 0]
            encart(f"Alerte : {vides} poste(s) vide(s) dans {len(manques)} case(s) huilerie × semaine. "
                   "Il n'y a pas assez de saisonniers ni d'intérimaires : M4 écrit une limite de lignes "
                   "(lignes_max) et l'orchestrateur relance M3 avec moins de lignes (boucle 2).", "erreur")
        else:
            encart("Tous les postes sont tenus : aucune huilerie ne manque de personnel, "
                   "la boucle 2 n'est pas déclenchée.", "succes")

        section("Effectif par huilerie et par semaine",
                "Barres : qui tient les postes. Losange : le besoin (12 postes par ligne lancée).")
        sites = list(dict.fromkeys(d["huilerie"]))
        choix = st.selectbox("Huilerie", ["Toutes"] + sites, key="m4_huilerie")
        vue = d if choix == "Toutes" else d[d["huilerie"] == choix]
        axe = [vue["huilerie"].str.split(" ").str[0], "S" + vue["semaine"].astype(str)]
        fig = go.Figure()
        for nom, couleur in COULEURS.items():
            fig.add_bar(x=axe, y=vue[nom], name=nom, marker_color=couleur)
        fig.add_scatter(x=axe, y=vue["postes_requis"], name="Besoin (postes)", mode="markers",
                        marker=dict(symbol="diamond", size=10, color=C["texte"]))
        fig.update_layout(barmode="stack", height=440, margin=dict(t=10, b=50),
                          legend=dict(orientation="h", y=1.08, traceorder="normal"), yaxis_title="Postes par jour")
        st.plotly_chart(fig, width="stretch")

        g1, g2 = st.columns(2)
        with g1:
            section("Coût salarial par huilerie", "Saisonniers et intérimaires, sur les 6 semaines.")
            cout = d.groupby("huilerie", as_index=False)[["saisonniers", "interimaires"]].sum()
            cout["Saisonniers"] = par_sem_saison * cout["saisonniers"]
            cout["Intérimaires"] = par_sem_interim * cout["interimaires"]
            fig = go.Figure()
            for nom in ("Saisonniers", "Intérimaires"):
                fig.add_bar(x=cout["huilerie"], y=cout[nom], name=nom, marker_color=COULEURS[nom])
            fig.update_layout(barmode="stack", height=340, margin=dict(t=10, b=10),
                              legend=dict(orientation="h", y=1.1), yaxis_title="DT")
            st.plotly_chart(fig, width="stretch")
        with g2:
            section("Lignes autorisées pour M3 (lignes_max)", "Message envoyé à M3 pour la boucle 2.")
            pivot = d.pivot(index="huilerie", columns="semaine", values="lignes_max")
            fig = go.Figure(go.Heatmap(z=pivot.values, x=[f"S{t}" for t in pivot.columns], y=pivot.index,
                                       text=pivot.values, texttemplate="%{text}", showscale=False,
                                       colorscale=[[0, C["rouge"]], [0.5, C["or"]], [1, C["vert"]]],
                                       zmin=0, zmax=max(2, int(pivot.values.max()))))
            fig.update_layout(height=340, margin=dict(t=10, b=10))
            st.plotly_chart(fig, width="stretch")

        moins_cher = d.loc[d["postes_requis"] < d["postes_requis"].max()]
        if not moins_cher.empty and vides == 0:
            exemple = moins_cher.iloc[0]
            a_savoir(f"À {exemple['huilerie']} en semaine {exemple['semaine']}, M3 ne lance qu'une ligne : "
                     f"le besoin tombe à {exemple['postes_requis']} postes et {exemple['saisonniers']} "
                     "saisonnier(s) suffisent. Le coût dépend donc directement des lignes lancées par M3.")
        else:
            a_savoir("Les saisonniers sont toujours pris avant les intérimaires : ils coûtent "
                     f"{fmt_decimal(par_sem_saison)} DT par semaine contre {fmt_decimal(par_sem_interim)} DT. "
                     "Un poste n'est laissé vide qu'en dernier recours.")


# =========================================================================== #
# 3. Le modèle expliqué (aide-mémoire)
# =========================================================================== #
with onglet_modele:
    section("En une phrase")
    a_savoir("Pour chaque huilerie et chaque semaine, M4 décide combien de saisonniers et d'intérimaires "
             "embaucher pour tenir tous les postes des lignes lancées par M3, au moindre coût.",
             titre="Ce que fait M4")

    section("Les ensembles", "Les « cases » pour lesquelles on décide.")
    nb_sites = 0 if personnel is None else personnel["id_site"].nunique()
    nb_sem = 0 if personnel is None else personnel["semaine"].nunique()
    fiche([("S : huileries ouvertes (décidées par M1)", f"{nb_sites} huileries"),
           ("T : semaines de récolte", f"{nb_sem} semaines"),
           ("Cases huilerie × semaine", f"{nb_sites * nb_sem}")])

    section("Les données (paramètres)", "Connues à l'avance, lues dans data/parametres.json.")
    grille([
        carte_symbole("Req", "Besoin en postes", "12 × lignes",
                      f"{p['postes_par_ligne']} postes par ligne lancée et par jour : 4 ouvriers × 3 équipes de 8 h "
                      "(l'huilerie tourne 24 h sur 24 pendant la récolte).", C["texte"]),
        carte_symbole("Perm", "Permanents", f"{p['permanents']}",
                      "Déjà sous contrat toute l'année. Payés de toute façon : hors du coût.", COULEURS["Permanents"]),
        carte_symbole("Pool", "Candidats saisonniers", f"{p['candidats_saisonniers']}",
                      "Le nombre maximum de saisonniers qu'on peut embaucher (ceux qui ont candidaté).",
                      COULEURS["Saisonniers"]),
        carte_symbole("Imax", "Intérimaires disponibles", f"{p['interimaires_max']}",
                      "Envoyés par une agence d'intérim. Plus chers, mais ils dépannent.", COULEURS["Intérimaires"]),
        carte_symbole("SMAG", "Salaire d'un saisonnier", f"{fmt_decimal(p['salaire_saisonnier_jour'], 3)} DT/j",
                      "Salaire minimum agricole garanti (référence [11] du PDF).", COULEURS["Saisonniers"]),
        carte_symbole("c<sub>I</sub>", "Coût d'un intérimaire", f"{fmt_decimal(p['cout_interimaire_jour'], 0)} DT/j",
                      "Salaire + commission de l'agence (hypothèse du PDF).", COULEURS["Intérimaires"]),
        carte_symbole("π", "Pénalité par poste vide", fmt_dt(p["penalite_poste_vide"]),
                      "Coût fictif, volontairement énorme : le solveur ne laisse un poste vide qu'en dernier recours.",
                      COULEURS["Postes vides"]),
        carte_symbole("7", "Jours par semaine", f"{p['jours']}",
                      "Les salaires sont journaliers : on multiplie par 7 pour la semaine.", C["gris"]),
    ])

    section("Les variables", "Ce que le solveur choisit, pour chaque case. Toujours des nombres entiers.")
    grille([
        carte_symbole("h<sub>st</sub>", "Saisonniers embauchés", "entier ≥ 0",
                      "Combien de saisonniers à l'huilerie s la semaine t.", COULEURS["Saisonniers"]),
        carte_symbole("i<sub>st</sub>", "Intérimaires embauchés", "entier ≥ 0",
                      "Combien d'intérimaires à l'huilerie s la semaine t.", COULEURS["Intérimaires"]),
        carte_symbole("e<sub>st</sub>", "Postes vides", "entier ≥ 0",
                      "Ce qui manque encore quand plus personne n'est disponible.", COULEURS["Postes vides"]),
    ], colonnes=3)

    section("La fonction objectif", "Ce qu'on rend le plus petit possible.")
    st.latex(r"\min \sum_{s \in S}\sum_{t \in T} \Big[\,7\,(\text{SMAG}\cdot h_{st} + c_I\cdot i_{st}) "
             r"+ \pi\cdot e_{st}\Big]")
    grille([
        carte_symbole("min Σ", "Le plus petit total", f"{nb_sites * nb_sem} cases",
                      "On additionne le coût de toutes les cases (huileries × semaines) et on cherche le plus petit.",
                      C["texte"]),
        carte_symbole("7·SMAG·h", "Coût des saisonniers", f"{fmt_decimal(par_sem_saison)} DT",
                      "7 jours × salaire d'un saisonnier, par personne et par semaine.", COULEURS["Saisonniers"]),
        carte_symbole("7·c<sub>I</sub>·i", "Coût des intérimaires", f"{fmt_decimal(par_sem_interim)} DT",
                      "7 jours × coût d'un intérimaire, par personne et par semaine.", COULEURS["Intérimaires"]),
        carte_symbole("π·e", "Pénalité des postes vides", fmt_dt(p["penalite_poste_vide"]),
                      "Par poste vide. Coût fictif : il n'est pas payé, il sert à éviter les postes vides.",
                      COULEURS["Postes vides"]),
    ])
    a_savoir(f"Comme {fmt_decimal(par_sem_saison)} < {fmt_decimal(par_sem_interim)} < {fmt_nombre(p['penalite_poste_vide'])}, "
             "le solveur prend d'abord les saisonniers, puis les intérimaires, et ne laisse un poste vide "
             "qu'en dernier recours.", titre="L'ordre de préférence")

    section("Les contraintes", "Les règles obligatoires, pour chaque case.")
    contraintes = [
        ("1", r"\text{Perm} + h_{st} + i_{st} + e_{st} \;\geq\; \text{Req}_{st}",
         "Couverture : chaque poste est tenu par quelqu'un, ou déclaré vide.",
         "Sans e, s'il manque du monde, le modèle serait impossible (« infaisable ») et ne donnerait rien. "
         "Avec e, il donne toujours un planning et dit combien de postes manquent."),
        ("2", r"h_{st} \;\leq\; \text{Pool}",
         "Candidats : pas plus de saisonniers que de personnes qui ont candidaté.",
         f"Avec {p['candidats_saisonniers']} candidats, on ne peut pas en embaucher {p['candidats_saisonniers'] + 1}."),
        ("3", r"i_{st} \;\leq\; I_{\max}",
         "Agence : pas plus d'intérimaires que l'agence n'en a.",
         f"L'agence en a {p['interimaires_max']} au maximum."),
    ]
    for numero, formule, titre, detail in contraintes:
        g, d_ = st.columns([2, 3])
        with g:
            st.latex(rf"({numero})\quad " + formule)
        with d_:
            html(etape(numero, titre, detail, C["olive"]))

    section("La taille du modèle")
    n = nb_sites * nb_sem
    fiche([("Variables : 3 (h, i, e) × cases", f"3 × {n} = {3 * n}"),
           ("Contraintes : 3 règles × cases", f"3 × {n} = {3 * n}")])

    section("La sortie et la boucle 2")
    html(etape("→", "lignes_max : le message pour M3",
               "Aucun poste vide : toutes les lignes de l'huilerie. "
               f"Postes vides : ⌊(permanents + saisonniers + intérimaires) / {p['postes_par_ligne']}⌋, "
               "arrondi vers le bas (on ne fait pas tourner une demi-ligne).", C["bleu"]))
    html(etape("↻", "Boucle 2 (orchestrateur)",
               "S'il reste des postes vides, l'orchestrateur relance M3 avec lignes_max, puis M4. "
               "3 passages au maximum.", C["bleu"]))

    section("Questions fréquentes")
    with st.expander("Pourquoi des variables entières (PLNE) ?"):
        st.write("On embauche des personnes entières : pas 2,4 saisonniers. Ici, la version continue donnerait "
                 "déjà des valeurs entières (coefficients 1 et bornes entières), mais les variables entières le garantissent.")
    with st.expander("Pourquoi une pénalité plutôt qu'une contrainte « tout couvrir » ?"):
        st.write("Une contrainte stricte rendrait le modèle infaisable dès qu'il manque du monde. La pénalité "
                 "garde le modèle résoluble et montre exactement où et combien il manque : c'est ce chiffre qui déclenche la boucle 2.")
    with st.expander("Pourquoi les permanents ne sont-ils pas dans le coût ?"):
        st.write("Ils sont payés quoi qu'on décide : c'est un coût fixe, qui ne change pas la décision.")
    with st.expander("Quelles sont les limites du modèle ?"):
        st.write("Pas de compétences (ouvrier qualifié, prime de technicité), pas de repos hebdomadaire, "
                 "le même nombre de candidats chaque semaine et dans chaque huilerie, et 12 postes par ligne "
                 "est une hypothèse du PDF.")


# =========================================================================== #
# 4. Simulateur : une seule case, résolue en direct par le même modèle
# =========================================================================== #
with onglet_simu:
    section("Simulateur", "Une huilerie, une semaine : changez les chiffres et suivez le raisonnement.")
    with panneau(cle="m4_simu"):
        s1, s2, s3, s4 = st.columns(4)
        lignes = s1.number_input("Lignes lancées par M3", 0, 4, 2, key="m4_simu_lignes")
        perm_s = s2.number_input("Permanents", 0, 100, int(p["permanents"]), key="m4_simu_perm")
        pool_s = s3.number_input("Candidats saisonniers", 0, 200, int(p["candidats_saisonniers"]), key="m4_simu_pool")
        imax_s = s4.number_input("Intérimaires disponibles", 0, 100, int(p["interimaires_max"]), key="m4_simu_imax")

    nb_lignes_simu = max(2, lignes)
    prod_simu = pd.DataFrame({"id_site": ["S01"], "semaine": [1], "olives_fraiches_t": [0.0],
                              "olives_stockees_t": [0.0], "lignes_lancees": [lignes], "huile_Q1_t": [0.0],
                              "huile_Q2_t": [0.0], "huile_Q3_t": [0.0]})
    hui_simu = pd.DataFrame({"id_site": ["S01"], "ville": ["Simulation"], "lat": [0.0], "lon": [0.0],
                             "capacite_t_jour": [0], "nb_lignes": [nb_lignes_simu], "cout_fixe_dt": [0]})
    params_simu = {**params, "permanents": perm_s, "pool_saisonniers": pool_s, "interim_max": imax_s}
    try:
        res = resoudre({"production": prod_simu, "huileries": hui_simu}, params_simu)
        r = res["sorties"]["personnel.csv"].iloc[0]
    except Exception as erreur:                       # Gurobi absent ou licence expirée
        encart(f"Le simulateur n'a pas pu résoudre : {erreur}", "erreur")
        r = None

    if r is not None:
        req, h, i, e = int(r["postes_requis"]), int(r["saisonniers"]), int(r["interimaires"]), int(r["postes_non_couverts"])
        perm_utiles = min(perm_s, req)
        reste1 = req - perm_utiles
        reste2 = reste1 - h
        reste3 = reste2 - i

        gauche, droite = st.columns([3, 2])
        with gauche:
            blocs = [
                etape("1", "Besoin", f"{p['postes_par_ligne']} postes × {lignes} ligne(s) = <b>{req} postes</b> par jour.",
                      C["texte"], f"reste {req}"),
                etape("2", "Permanents", f"{perm_utiles} poste(s) tenus par les permanents (déjà payés, coût 0).",
                      COULEURS["Permanents"], f"reste {reste1}"),
                etape("3", "Saisonniers", f"On en embauche <b>{h}</b> (au plus {pool_s} candidats) : "
                      f"{h} × {fmt_decimal(par_sem_saison)} = {fmt_dt(h * par_sem_saison)}.",
                      COULEURS["Saisonniers"], f"reste {reste2}"),
                etape("4", "Intérimaires", f"On en prend <b>{i}</b> (au plus {imax_s} à l'agence) : "
                      f"{i} × {fmt_decimal(par_sem_interim)} = {fmt_dt(i * par_sem_interim)}.",
                      COULEURS["Intérimaires"], f"reste {reste3}"),
                etape("5", "Postes vides", f"<b>{e}</b> poste(s) vide(s) : {e} × {fmt_nombre(p['penalite_poste_vide'])} = "
                      f"{fmt_dt(e * p['penalite_poste_vide'])} (fictif).", COULEURS["Postes vides"]),
            ]
            html(fleche().join(blocs))
        with droite:
            fig = go.Figure(go.Waterfall(
                x=["Besoin", "Permanents", "Saisonniers", "Intérimaires", "Postes vides"],
                y=[req, -perm_utiles, -h, -i, -e], measure=["absolute", "relative", "relative", "relative", "relative"],
                text=[req, -perm_utiles, -h, -i, -e], textposition="outside",
                increasing=dict(marker_color=C["texte"]), decreasing=dict(marker_color=C["vert"]),
                totals=dict(marker_color=C["olive"]), connector=dict(line=dict(color=C["bord"]))))
            fig.update_layout(height=360, margin=dict(t=20, b=10), showlegend=False, yaxis_title="Postes")
            st.plotly_chart(fig, width="stretch")
            grille([
                carte_symbole("Coût", "Coût de la semaine", f"{fmt_decimal(res['objectif'])} DT",
                              "La valeur de la fonction objectif.", C["olive"]),
                carte_symbole("lignes_max", "Envoyé à M3", f"{int(r['lignes_max'])}",
                              "Lignes que le personnel permet de faire tourner.", C["bleu"]),
            ], colonnes=2)
        if e > 0:
            encart(f"Il manque {e} poste(s) : lignes_max = ⌊({perm_s} + {h} + {i}) / {p['postes_par_ligne']}⌋ = "
                   f"{int(r['lignes_max'])}. La boucle 2 relancerait M3 avec cette limite.", "attention")
        else:
            encart("Tous les postes sont tenus : lignes_max = toutes les lignes de l'huilerie.", "succes")
        st.caption("Le simulateur appelle la même fonction resoudre() que le module, sur une seule case. "
                   "Exemple de la fiche : 2 lignes, 10 permanents, 10 candidats, 6 intérimaires → 10 saisonniers, "
                   "4 intérimaires, 2 473,52 DT.")


# =========================================================================== #
# 5. Fichier produit
# =========================================================================== #
with onglet_fichier:
    if personnel is None or personnel.empty:
        vide()
    else:
        section("personnel.csv", "Une ligne par huilerie et par semaine. Relu par M3 pour la boucle 2.")
        afficher_tableau(personnel, hauteur=420)
        telecharger_csv(personnel, "personnel.csv", cle="m4")
    hypotheses = (metrics or {}).get("hypotheses") or []
    if hypotheses:
        section("Hypothèses du modèle")
        html("<ul>" + "".join(f"<li>{_html.escape(h)}</li>" for h in hypotheses) + "</ul>")


# =========================================================================== #
# 6. C'est quoi une ligne ? (aide-mémoire : d'où vient le « 12 » du modèle)
# =========================================================================== #
def machine(icone: str, titre: str, texte: str, couleur: str) -> str:
    """Une étape de la ligne de trituration (petite carte avec icône)."""
    return (f'<div style="flex:1;min-width:0;background:{C["carte"]};border:1px solid {C["bord"]};'
            f'border-top:4px solid {couleur};border-radius:10px;padding:12px 10px;text-align:center">'
            f'<div style="font-size:1.8rem;line-height:1.2">{icone}</div>'
            f'<div style="font-weight:700;color:{C["texte"]};margin-top:4px">{titre}</div>'
            f'<div style="color:{C["texte_doux"]};font-size:.85rem;margin-top:4px">{texte}</div></div>')


def fleche_droite() -> str:
    return f'<div style="align-self:center;color:{C["gris"]};font-size:1.3rem;padding:0 2px">➜</div>'


with onglet_ligne:
    section("C'est quoi une ligne ?", "Aide-mémoire : d'où vient le « 12 » du modèle M4.")
    a_savoir("Une ligne de trituration, c'est l'ensemble des machines qui transforme les olives en huile, "
             "comme un tapis roulant. Elle commence quand les olives entrent et se termine quand l'huile sort.")

    # --- 1. La ligne, du début à la fin -------------------------------------
    section("1. Une ligne, du début à la fin", "Schéma simplifié d'une ligne de trituration.")
    etapes_ligne = [
        ("🫒", "Olives", "Les olives reçues de la collecte (M2) entrent dans la ligne.", C["olive_fonce"]),
        ("💧", "Lavage", "On enlève les feuilles et on lave les olives.", C["bleu"]),
        ("⚙️", "Broyage", "Les olives sont écrasées en pâte.", C["gris"]),
        ("🌀", "Malaxage", "La pâte est mélangée doucement pour libérer l'huile.", C["or"]),
        ("🔄", "Décanteur", "Une centrifugeuse sépare l'huile de l'eau et des grignons.", C["vert"]),
        ("🛢️", "Huile", "L'huile sort de la ligne : c'est la production comptée par M3.", C["olive_fonce"]),
    ]
    blocs = []
    for k, (ico, titre, texte, coul) in enumerate(etapes_ligne):
        if k:
            blocs.append(fleche_droite())
        blocs.append(machine(ico, titre, texte, coul))
    html(f'<div style="display:flex;gap:6px;align-items:stretch;margin:6px 0">{"".join(blocs)}</div>')
    html(f'<div style="display:flex;justify-content:space-between;color:{C["texte_doux"]};font-size:.85rem;'
         f'border-top:2px dashed {C["bord"]};padding-top:4px;margin-bottom:10px">'
         f'<span>▲ début de la ligne : les olives entrent</span><span>fin de la ligne : l\'huile sort ▲</span></div>')

    # --- 2. Une huilerie = plusieurs lignes ---------------------------------
    k = p["postes_par_ligne"]
    section("2. Une huilerie a plusieurs lignes", "Des machines identiques, côte à côte.")
    grille([
        carte_symbole("1 ligne", "Peu d'olives", f"{k} postes",
                      "Si peu d'olives arrivent, M3 ne lance qu'une ligne : l'autre reste arrêtée.", C["olive_fonce"]),
        carte_symbole("2 lignes", "Beaucoup d'olives", f"{2 * k} postes",
                      "Si beaucoup d'olives arrivent, M3 lance les deux lignes pour tout triturer à temps.",
                      C["vert"]),
        carte_symbole("Qui décide ?", "M3 Production", "lignes_lancees",
                      "C'est M3 qui choisit chaque semaine le nombre de lignes lancées dans chaque huilerie.",
                      C["or"]),
    ], colonnes=3)

    # --- 3. Du nombre de lignes au nombre de postes ------------------------
    section("3. Combien de personnes pour une ligne ?", "Hypothèse du projet (partie E du PDF).")
    grille([
        carte_symbole("4", "Ouvriers à la fois", "par équipe",
                      "Il faut 4 personnes en même temps pour faire marcher la ligne.", C["olive_fonce"]),
        carte_symbole("× 3", "Équipes de 8 h", "24 h sur 24",
                      "Pendant la récolte, la ligne tourne jour et nuit : 6 h-14 h, 14 h-22 h, 22 h-6 h.", C["or"]),
        carte_symbole(f"= {k}", "Postes par ligne et par jour", "k dans le modèle",
                      f"1 ligne lancée → {k} postes ; 2 lignes → {2 * k} postes. C'est le besoin Req de M4.",
                      C["vert"]),
    ], colonnes=3)
    equipes = "".join(
        f'<div style="flex:1;background:{C["carte"]};border:1px solid {C["bord"]};border-radius:10px;'
        f'padding:10px;text-align:center"><div style="font-weight:700;color:{C["texte"]}">{nom}</div>'
        f'<div style="color:{C["texte_doux"]};font-size:.85rem">{heures}</div>'
        f'<div style="font-size:1.5rem;margin-top:4px">👷👷👷👷</div></div>'
        for nom, heures in [("Équipe du matin", "6 h → 14 h"), ("Équipe de l'après-midi", "14 h → 22 h"),
                            ("Équipe de nuit", "22 h → 6 h")])
    html(f'<div style="display:flex;gap:12px;margin:4px 0 14px">{equipes}</div>')

    # --- 4. Le lien avec la chaîne -------------------------------------------
    section("4. Ligne et chaîne : ne pas confondre")
    grille([
        carte_symbole("Chaîne", "M1 → M9", "tout le projet",
                      "Le parcours complet de l'olive : de l'oliveraie au client.", C["olive_fonce"]),
        carte_symbole("Ligne", "Dans M3 et M4", "une machine",
                      "Seulement la machine de l'huilerie qui transforme les olives en huile.", C["vert"]),
    ], colonnes=2)
    html(etape("1", "M3 décide combien de lignes lancer",
               "Selon les olives reçues, 1 ou 2 lignes par huilerie et par semaine.", C["olive_fonce"])
         + fleche()
         + etape("2", "M4 trouve les personnes",
                 f"{k} postes par ligne : permanents, puis saisonniers, puis intérimaires.", C["vert"])
         + fleche()
         + etape("3", "Boucle 2 s'il manque du monde",
                 "M4 renvoie lignes_max : M3 est relancé avec moins de lignes.", C["rouge"]))
    if personnel is not None and not personnel.empty:
        total_lignes = int(personnel["postes_requis"].sum() // k)
        encart(f"Dans le scénario actuel, M3 lance {total_lignes} lignes au total (toutes huileries et semaines), "
               f"soit {int(personnel['postes_requis'].sum())} postes par jour à couvrir.", "succes")

    # --- 5. La phrase à retenir ----------------------------------------------
    a_savoir(f"À retenir : une ligne est l'ensemble des machines qui transforme les olives en huile. "
             f"M3 décide combien en lancer ; chaque ligne lancée demande {k} postes par jour "
             f"(4 ouvriers × 3 équipes de 8 h), que M4 doit couvrir au moindre coût.")

pied_page()
