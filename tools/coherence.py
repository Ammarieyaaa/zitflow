"""Controles avances du contrat : types et coherence entre fichiers (tache 3, Membre 3).

Utilise par tools/validate_contract.py. Un controle est ignore si un des fichiers
dont il depend est absent ou fictif (mock) : on ne juge pas la coherence d'un faux fichier.
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

TOL_T = 0.01          # tolerance en tonnes
NB_SEMAINES = 6       # horizon (B1 du document)
COLONNES_ENTIERES = {
    "semaine", "lignes_lancees", "permanents", "saisonniers", "interimaires",
    "postes_requis", "postes_non_couverts", "lignes_max", "ordre", "id_camion",
}


# ------------------------------------------------------------------- types
def verifier_types(df: pd.DataFrame, fichier: str) -> list[str]:
    erreurs = []
    for col in COLONNES_ENTIERES & set(df.columns):
        num = pd.to_numeric(df[col], errors="coerce").dropna()
        if (num != num.round()).any():
            erreurs.append(f"{fichier} : {col} doit etre un entier")
    if "semaine" in df.columns:
        sem = pd.to_numeric(df["semaine"], errors="coerce").dropna()
        if ((sem < 1) | (sem > NB_SEMAINES)).any():
            erreurs.append(f"{fichier} : semaine hors de 1..{NB_SEMAINES}")
    return erreurs


# --------------------------------------------------------------- chargement
def charger_sorties(base: Path, producer: dict, modules: dict, statut_mock: str):
    """Lit les CSV de outputs/<scenario>/<mX_nom>/ ; renvoie (dict, fichiers fictifs)."""
    sorties, fictifs = {}, set()
    for fichier, code in producer.items():
        dossier = base / modules[code]
        chemin = dossier / fichier
        if not chemin.exists():
            continue
        try:
            sorties[fichier] = pd.read_csv(chemin, encoding="utf-8")
        except Exception:
            continue  # deja signale par la validation du module
        try:
            m = json.loads((dossier / "metrics.json").read_text(encoding="utf-8"))
            if m.get("statut") == statut_mock:
                fictifs.add(fichier)
        except Exception:
            pass
    return sorties, fictifs


# ----------------------------------------------------------------- controles
def _huile_longue(prod: pd.DataFrame) -> pd.DataFrame:
    cols = {"huile_Q1_t": "Q1", "huile_Q2_t": "Q2", "huile_Q3_t": "Q3"}
    long = prod.melt(id_vars=["id_site", "semaine"], value_vars=list(cols),
                     var_name="q", value_name="huile_t")
    long["id_qualite"] = long["q"].map(cols)
    return long[["id_site", "semaine", "id_qualite", "huile_t"]]


def c_collecte(S, P, scenario, data_dir):
    col, ouv = S["collecte.csv"], S["huileries_ouvertes.csv"]
    inconnus = set(col["id_site"]) - set(ouv["id_site"])
    err = [f"M2 : collecte.csv envoie des olives a des huileries non ouvertes {sorted(inconnus)}"] if inconnus else []
    return err, []


def c_recolte(S, P, scenario, data_dir):
    """Bilan M2 sur la référence : collecté + perdu = récolté (par zone et semaine)."""
    chemin = Path(data_dir) / "recolte.csv"
    if scenario != "reference" or not chemin.exists():
        return [], []
    rec = pd.read_csv(chemin).set_index(["id_zone", "semaine"])["olives_t"]
    col = S["collecte.csv"].groupby(["id_zone", "semaine"])["olives_t"].sum()
    per = S["olives_perdues.csv"].groupby(["id_zone", "semaine"])["olives_perdues_t"].sum()
    df = rec.to_frame("rec").join(col.rename("col"), how="left").join(per.rename("per"), how="left").fillna(0.0)
    ecart = (df["col"] + df["per"] - df["rec"]).abs()
    faux = df[ecart > TOL_T]
    if len(faux):
        return [f"M2 : collecte + olives_perdues != recolte.csv ({len(faux)} ligne(s))"], []
    return [], []


def c_production(S, P, scenario, data_dir):
    err, av = [], []
    prod, col, ouv = S["production.csv"], S["collecte.csv"], S["huileries_ouvertes.csv"]
    inconnus = set(prod["id_site"]) - set(ouv["id_site"])
    if inconnus:
        err.append(f"M3 : production.csv contient des huileries non ouvertes {sorted(inconnus)}")
    nb = ouv.set_index("id_site")["nb_lignes"]
    trop = prod[prod["lignes_lancees"] > prod["id_site"].map(nb)]
    if len(trop):
        err.append(f"M3 : lignes_lancees > nb_lignes pour {len(trop)} ligne(s)")
    recu = col.groupby(["id_site", "semaine"])["olives_t"].sum()
    p = prod.set_index(["id_site", "semaine"])
    absentes = [k for k, v in recu.items() if v > TOL_T and k not in p.index]
    if absentes:
        err.append(f"M3 : olives recues sans ligne de production pour {absentes[:5]}")
    m = p.join(recu.rename("recu")).fillna({"recu": 0.0})
    m["traite"] = m["olives_fraiches_t"] + m["olives_stockees_t"]
    exces = m[m["traite"] > m["recu"] + TOL_T]
    if len(exces):
        err.append(f"M3 : olives fraiches + mises en stock > olives recues ({len(exces)} ligne(s))")
    nt = float((m["recu"] - m["traite"]).clip(lower=0).sum())
    if nt > TOL_T:
        av.append(f"M3 : {nt:.1f} t d'olives non traitees (capacite ou lignes_max insuffisants)")
    return err, av


def c_huile(S, P, scenario, data_dir):
    prod = S["production.csv"].sort_values(["id_site", "semaine"]).copy()
    if prod.empty:
        return [], []
    err = []
    derniere = int(prod["semaine"].max())
    stock_final = prod[prod["semaine"] == derniere]
    reste = stock_final[stock_final["olives_stockees_t"] > TOL_T]
    if len(reste):
        err.append(f"M3 : stock final non nul en semaine {derniere} ({len(reste)} huilerie(s))")

    # P1_st = stock de la semaine précédente (0 la 1re semaine)
    prod["stock_prec"] = prod.groupby("id_site")["olives_stockees_t"].shift(1).fillna(0.0)
    prod["huile_tot"] = prod["huile_Q1_t"] + prod["huile_Q2_t"] + prod["huile_Q3_t"]
    prod["attendu"] = P["rendement"] * (prod["olives_fraiches_t"] + prod["stock_prec"])
    ecart = (prod["huile_tot"] - prod["attendu"]).abs()
    tol = prod["attendu"].mul(1e-4).clip(lower=TOL_T)
    faux = prod[ecart > tol]
    if len(faux):
        err.append(f"M3 : huile produite != rendement x olives triturees ({len(faux)} ligne(s))")

    chemin_q = Path(data_dir) / "qualites.csv"
    if chemin_q.exists():
        qdf = pd.read_csv(chemin_q).set_index("id_qualite")
        for q in ("Q1", "Q2", "Q3"):
            att_q = P["rendement"] * (
                float(qdf.at[q, "part_fraiches"]) * prod["olives_fraiches_t"]
                + float(qdf.at[q, "part_stockees"]) * prod["stock_prec"]
            )
            if ((prod[f"huile_{q}_t"] - att_q).abs() > att_q.mul(1e-4).clip(lower=TOL_T)).any():
                err.append(f"M3 : huile_{q}_t incoherente avec qualites.csv")
    return err, []


def c_personnel(S, P, scenario, data_dir):
    err = []
    pers = S["personnel.csv"].set_index(["id_site", "semaine"])
    prod = S["production.csv"].set_index(["id_site", "semaine"])
    j = pers.join(prod[["lignes_lancees"]], how="inner")
    if len(j) < len(pers):
        err.append("M4 : personnel.csv contient des (huilerie, semaine) absents de production.csv")
    faux = j[j["postes_requis"] != P["postes_par_ligne_jour"] * j["lignes_lancees"]]
    if len(faux):
        err.append(f"M4 : postes_requis != postes_par_ligne x lignes_lancees ({len(faux)} ligne(s))")
    eff = j["permanents"] + j["saisonniers"] + j["interimaires"] + j["postes_non_couverts"]
    if (eff < j["postes_requis"]).any():
        err.append("M4 : effectif + postes non couverts < postes requis")
    dispo = j["permanents"] + j["saisonniers"] + j["interimaires"]
    incomplets = j[j["postes_non_couverts"] > 0]
    if len(incomplets):
        lignes_att = (dispo.loc[incomplets.index] // P["postes_par_ligne_jour"]).astype(int)
        if (incomplets["lignes_max"] != lignes_att).any():
            err.append("M4 : lignes_max != floor(effectif / postes_par_ligne) quand postes_non_couverts > 0")
    if "huileries_ouvertes.csv" in S:
        nb = S["huileries_ouvertes.csv"].set_index("id_site")["nb_lignes"]
        complets = j[j["postes_non_couverts"] == 0].reset_index()
        if len(complets) and (complets["lignes_max"] != complets["id_site"].map(nb)).any():
            err.append("M4 : lignes_max != nb_lignes quand postes_non_couverts == 0")
    return err, []


def c_melange(S, P, scenario, data_dir):
    err = []
    mel, prod, pf = S["melange.csv"], S["production.csv"], S["produits_finis.csv"]
    use = mel.groupby(["id_site", "id_qualite", "semaine"])["quantite_t"].sum()
    dispo = _huile_longue(prod).set_index(["id_site", "id_qualite", "semaine"])["huile_t"]
    j = use.to_frame("use").join(dispo, how="left").fillna({"huile_t": 0.0})
    if (j["use"] > j["huile_t"] + TOL_T).any():
        err.append("M5 : melange utilise plus d'huile que M3 n'en produit (par huilerie, qualite, semaine)")
    vol = mel.groupby(["id_produit", "semaine"])["quantite_t"].sum()
    pfv = pf.set_index(["id_produit", "semaine"])["volume_t"]
    d = vol.to_frame("mel").join(pfv, how="outer").fillna(0.0)
    if ((d["mel"] - d["volume_t"]).abs() > TOL_T).any():
        err.append("M5 : produits_finis.volume_t != somme de melange.quantite_t")
    return err, []


def c_acidite(S, P, scenario, data_dir):
    chemin = Path(data_dir) / "produits.csv"
    if not chemin.exists():
        return [], []
    prods = pd.read_csv(chemin).set_index("id_produit")["acidite_max_pct"]
    pf = S["produits_finis.csv"]
    hors = pf[pf["acidite_pct"] > pf["id_produit"].map(prods) + 1e-6]
    return ([f"M5 : acidite au-dessus du maximum du produit ({len(hors)} ligne(s))"] if len(hors) else []), []


def c_conditionnement(S, P, scenario, data_dir):
    cond = S["conditionnement.csv"].groupby(["id_produit", "semaine"])["volume_t"].sum()
    pf = S["produits_finis.csv"].set_index(["id_produit", "semaine"])["volume_t"]
    d = cond.to_frame("cond").join(pf, how="outer").fillna(0.0)
    if ((d["cond"] - d["volume_t"]).abs() > TOL_T).any():
        return ["M6 : conditionnement.csv != produits_finis.csv (tout le produit doit etre conditionne)"], []
    return [], []


def c_ventes(S, P, scenario, data_dir):
    err = []
    v, cond = S["ventes.csv"], S["conditionnement.csv"]
    vendu_sem = v.groupby(["id_produit", "id_format", "semaine"])["volume_t"].sum()
    dispo_sem = cond.groupby(["id_produit", "id_format", "semaine"])["volume_t"].sum()
    d = vendu_sem.to_frame("vendu").join(dispo_sem.rename("cond"), how="outer").fillna(0.0).sort_index()
    cum = d.groupby(level=[0, 1]).cumsum()
    if (cum["vendu"] > cum["cond"] + TOL_T).any():
        err.append("M7 : ventes cumulees > volumes conditionnes cumules (par produit, format et semaine)")
    return err, []


def c_marches(S, P, scenario, data_dir):
    """Demande et contrats : valables seulement pour la reference (les scenarios changent la demande)."""
    chemin = Path(data_dir) / "marches.csv"
    if scenario != "reference" or not chemin.exists():
        return [], []
    mk = pd.read_csv(chemin).set_index("id_marche")
    v, man = S["ventes.csv"], S["manques.csv"]
    vm = v.groupby(["id_marche", "semaine"])["volume_t"].sum()
    err = []
    for (m, t), q in vm.items():
        if q > mk.loc[m, "demande_t_sem"] + TOL_T:
            err.append(f"M7 : ventes {m} semaine {t} ({q:.1f} t) > demande ({mk.loc[m, 'demande_t_sem']} t)")
    mq = man.groupby(["id_marche", "semaine"])["manque_t"].sum()
    for m in mk.index:
        for t in range(1, NB_SEMAINES + 1):
            vendu = float(vm.get((m, t), 0.0))
            manque = float(mq.get((m, t), 0.0))
            if vendu + manque < mk.loc[m, "contrat_min_t_sem"] - TOL_T:
                err.append(f"M7 : contrat {m} semaine {t} non couvert ni declare en manque")
    return err[:10], []


def c_tournees(S, P, scenario, data_dir):
    tr = S["tournees.csv"]
    err = []
    if (tr["charge_t"] > P["cap_camion_t"] + TOL_T).any():
        err.append("M9 : charge_t depasse la capacite du camion")
    if (tr["arrivee_min"] > P["journee_min"]).any():
        err.append("M9 : arrivee apres la fin de la journee")
    return err, []


CONTROLES = [
    ("collecte vs huileries ouvertes", ["collecte.csv", "huileries_ouvertes.csv"], c_collecte),
    ("collecte + pertes vs recolte", ["collecte.csv", "olives_perdues.csv"], c_recolte),
    ("production vs collecte", ["production.csv", "collecte.csv", "huileries_ouvertes.csv"], c_production),
    ("rendement en huile", ["production.csv"], c_huile),
    ("personnel vs production", ["personnel.csv", "production.csv"], c_personnel),
    ("melange vs production", ["melange.csv", "production.csv", "produits_finis.csv"], c_melange),
    ("acidite des produits", ["produits_finis.csv"], c_acidite),
    ("conditionnement vs produits finis", ["conditionnement.csv", "produits_finis.csv"], c_conditionnement),
    ("ventes vs conditionnement", ["ventes.csv", "conditionnement.csv"], c_ventes),
    ("demande et contrats", ["ventes.csv", "manques.csv"], c_marches),
    ("tournees", ["tournees.csv"], c_tournees),
]


def verifier_coherence(sorties, fictifs, params, scenario, data_dir):
    """Renvoie (erreurs, avertissements, controles ignores)."""
    erreurs, avert, ignores = [], [], []
    for nom, requis, fonction in CONTROLES:
        if any(f not in sorties or f in fictifs for f in requis):
            ignores.append(nom)
            continue
        try:
            e, a = fonction(sorties, params, scenario, data_dir)
        except Exception as exc:  # colonne inattendue, etc.
            e, a = [f"controle '{nom}' impossible : {exc!r}"], []
        erreurs += e
        avert += a
    return erreurs, avert, ignores