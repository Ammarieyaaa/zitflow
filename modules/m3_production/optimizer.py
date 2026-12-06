"""M3 - Planification de la production (PLM).

Pour chaque huilerie ouverte s et chaque semaine t, decide :
  P0[s,t] olives triturees fraiches, P1[s,t] olives stockees triturees,
  S[s,t]  olives mises en stock,     w[s,t]  lignes lancees (entier),
  U[s,t]  olives non traitees (variable d'ecart, penalisee : evite l'infaisabilite).

Commande : python -m modules.m3_production.optimizer [--scenario reference]
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import gurobipy as gp
import pandas as pd
from gurobipy import GRB

REPO_ROOT = Path(__file__).resolve().parents[2]
MOCKS_DIR = REPO_ROOT / "mocks"

OUTPUT_COLUMNS = [
    "id_site", "semaine", "olives_fraiches_t", "olives_stockees_t",
    "lignes_lancees", "huile_Q1_t", "huile_Q2_t", "huile_Q3_t",
]

# Noms de colonnes possibles (adapter ici si data/make_data.py en utilise d'autres)
COLS_QUAL_ID = ["id_qualite", "id_q", "qualite"]
COLS_QUAL_FRAIS = ["part_frais", "part_fraiches", "alpha0", "frais_pct", "frais"]
COLS_QUAL_STOCKE = ["part_stocke", "part_stockees", "alpha1", "stocke_pct", "stocke"]
COLS_PROD_ID = ["id_produit", "id_p", "produit"]
COLS_PROD_PRIX = ["prix_dt_t", "prix_vrac_dt_t", "prix"]

# Correspondance qualite -> produit pour valoriser l'huile (hypothese a citer dans le rapport)
MAPPING_QUALITE_PRODUIT = {"Q1": "EV", "Q2": "V", "Q3": "VC"}
JOURS_PAR_SEMAINE = 7


# ----------------------------------------------------------------- utilitaires
def _col(df: pd.DataFrame, candidats: list[str], fichier: str) -> str:
    for c in candidats:
        if c in df.columns:
            return c
    raise KeyError(f"{fichier}: aucune colonne parmi {candidats} (colonnes: {list(df.columns)})")


def _locate(name: str, inputs_dir: Path) -> Path:
    """Vrai fichier dans inputs_dir, sinon le mock (regle du contrat de donnees)."""
    # 1) vrai fichier dans inputs_dir (a plat, ou dans un sous-dossier de module)
    # 2) sinon le mock dans mocks/ (a plat, ou dans mocks/mX_nom/)
    for base in (Path(inputs_dir), MOCKS_DIR):
        p = base / name
        if p.exists():
            return p
        trouves = sorted(base.rglob(name)) if base.exists() else []
        if trouves:
            return trouves[0]
    raise FileNotFoundError(f"{name} introuvable dans {inputs_dir} et dans mocks/")


def _as_share(series: pd.Series) -> pd.Series:
    """Accepte 0.55 ou 55 (pourcentage)."""
    return series / 100.0 if series.sum() > 1.5 else series


def _write_outputs(out_dir: Path, df: pd.DataFrame, metrics: dict) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    df.reindex(columns=OUTPUT_COLUMNS).to_csv(out_dir / "production.csv", index=False)
    (out_dir / "metrics.json").write_text(
        json.dumps(metrics, indent=2, ensure_ascii=False), encoding="utf-8"
    )


# ------------------------------------------------------------------- lecture
def _lire_entrees(data_dir: Path, inputs_dir: Path, params: dict) -> dict:
    g = json.loads((data_dir / "parametres.json").read_text(encoding="utf-8"))
    qual = pd.read_csv(data_dir / "qualites.csv")
    prod = pd.read_csv(data_dir / "produits.csv")
    sites = pd.read_csv(_locate("huileries_ouvertes.csv", inputs_dir))
    collecte = pd.read_csv(_locate("collecte.csv", inputs_dir))

    qid = _col(qual, COLS_QUAL_ID, "qualites.csv")
    a0 = dict(zip(qual[qid], _as_share(qual[_col(qual, COLS_QUAL_FRAIS, "qualites.csv")])))
    a1 = dict(zip(qual[qid], _as_share(qual[_col(qual, COLS_QUAL_STOCKE, "qualites.csv")])))
    pid = _col(prod, COLS_PROD_ID, "produits.csv")
    prix = dict(zip(prod[pid], prod[_col(prod, COLS_PROD_PRIX, "produits.csv")]))
    mapping = params.get("mapping_qualite_produit", MAPPING_QUALITE_PRODUIT)
    valeur = {q: float(prix[mapping[q]]) for q in a0}

    # Lignes maximum (boucle 2) : personnel.csv de M4 s'il existe, sinon pas de limite
    lignes_max = {}
    if not params.get("ignorer_personnel", False):
        try:
            pers = pd.read_csv(_locate("personnel.csv", inputs_dir))
            lignes_max = {
                (r.id_site, int(r.semaine)): int(r.lignes_max) for r in pers.itertuples()
            }
        except FileNotFoundError:
            pass

    return dict(g=g, a0=a0, a1=a1, valeur=valeur, sites=sites,
                collecte=collecte, lignes_max=lignes_max)


# --------------------------------------------------------------------- modele
def run(data_dir=None, inputs_dir=None, out_dir=None, params=None, scenario=None) -> dict:
    """Deux modes d'appel : run(scenario="reference", params=...) (orchestrateur)
    ou run(data_dir, inputs_dir, out_dir, params) (tests, usage direct)."""
    params = dict(params or {})
    if scenario is not None:
        base = REPO_ROOT / "outputs" / scenario
        if data_dir is None:
            data_dir = base / "data" if (base / "data").exists() else REPO_ROOT / "data"
        inputs_dir = inputs_dir or base
        out_dir = out_dir or base / Path(__file__).resolve().parent.name
    data_dir, inputs_dir, out_dir = Path(data_dir), Path(inputs_dir), Path(out_dir)
    t0 = time.time()
    metrics = {
        "module": "M3", "statut": "infaisable", "objectif": 0.0,
        "temps_resolution_s": 0.0, "nb_variables": 0, "nb_contraintes": 0,
        "indicateurs": {}, "hypotheses": [],
    }
    try:
        e = _lire_entrees(data_dir, inputs_dir, params)
    except Exception as exc:  # fichier manquant, colonne inconnue...
        metrics["hypotheses"] = [f"erreur de lecture: {exc}"]
        _write_outputs(out_dir, pd.DataFrame(columns=OUTPUT_COLUMNS), metrics)
        print(f"[M3] ERREUR: {exc}")
        return metrics

    g, a0, a1, valeur = e["g"], e["a0"], e["a1"], e["valeur"]
    rho = float(g["rendement"])
    K = float(g["cout_lancement_ligne_dt"])
    c = float(g["cout_trituration_dt_t"])
    h = float(g["cout_stock_olives_dt_t"])
    pi = float(g["penalite_olive_perdue_dt_t"])
    jours = params.get("jours_par_semaine", JOURS_PAR_SEMAINE)

    sites = e["sites"]
    S_ids = list(sites["id_site"])
    nb_lignes = dict(zip(sites["id_site"], sites["nb_lignes"].astype(int)))
    cap_ligne = {
        s: float(cap) / nb_lignes[s] * jours
        for s, cap in zip(sites["id_site"], sites["capacite_t_jour"])
    }
    nb_sem = int(params.get("nb_semaines", e["collecte"]["semaine"].max()))
    T = list(range(1, nb_sem + 1))
    Q = list(a0)

    R = e["collecte"].groupby(["id_site", "semaine"])["olives_t"].sum().to_dict()
    W = {(s, t): min(nb_lignes[s], max(0, e["lignes_max"].get((s, t), nb_lignes[s])))
         for s in S_ids for t in T}

    m = gp.Model("M3_production")
    m.Params.OutputFlag = params.get("OutputFlag", 0)
    m.Params.TimeLimit = params.get("TimeLimit", 60)
    m.Params.MIPGap = params.get("MIPGap", 0.02)

    P0 = m.addVars(S_ids, T, lb=0.0, name="P0")
    P1 = m.addVars(S_ids, T, lb=0.0, name="P1")
    St = m.addVars(S_ids, T, lb=0.0, name="S")
    U = m.addVars(S_ids, T, lb=0.0, name="U")
    w = m.addVars(S_ids, T, vtype=GRB.INTEGER, lb=0, ub=W, name="w")  # entier !

    for s in S_ids:
        for t in T:
            m.addConstr(P0[s, t] + St[s, t] + U[s, t] == R.get((s, t), 0.0), f"c1_{s}_{t}")
            m.addConstr(P1[s, t] == (St[s, t - 1] if t > 1 else 0.0), f"c2_{s}_{t}")
            m.addConstr(P0[s, t] + P1[s, t] <= cap_ligne[s] * w[s, t], f"c4_{s}_{t}")
        m.addConstr(St[s, T[-1]] == 0.0, f"c3_{s}")

    cout = gp.quicksum(
        K * w[s, t] + c * (P0[s, t] + P1[s, t]) + h * St[s, t] + pi * U[s, t]
        for s in S_ids for t in T
    )
    valeur_huile = gp.quicksum(
        valeur[q] * rho * (a0[q] * P0[s, t] + a1[q] * P1[s, t])
        for s in S_ids for t in T for q in Q
    )
    m.setObjective(cout - valeur_huile, GRB.MINIMIZE)
    m.update()
    metrics["nb_variables"], metrics["nb_contraintes"] = m.NumVars, m.NumConstrs

    m.optimize()
    metrics["temps_resolution_s"] = round(time.time() - t0, 3)

    if m.SolCount == 0:
        _write_outputs(out_dir, pd.DataFrame(columns=OUTPUT_COLUMNS), metrics)
        print("[M3] infaisable")
        return metrics

    metrics["statut"] = "optimal" if m.Status == GRB.OPTIMAL else "faisable"
    metrics["objectif"] = round(m.ObjVal, 2)

    def val(v):
        x = v.X
        return 0.0 if abs(x) < 1e-6 else round(x, 6)

    rows = []
    for s in S_ids:
        for t in T:
            p0, p1 = val(P0[s, t]), val(P1[s, t])
            row = {
                "id_site": s, "semaine": t,
                "olives_fraiches_t": p0,
                "olives_stockees_t": val(St[s, t]),  # = olives MISES en stock cette semaine (S)
                "lignes_lancees": int(round(w[s, t].X)),
            }
            for q in Q:
                row[f"huile_{q}_t"] = round(rho * (a0[q] * p0 + a1[q] * p1), 6)
            rows.append(row)
    df = pd.DataFrame(rows)

    huile_tot = float(sum(df[f"huile_{q}_t"].sum() for q in Q))
    metrics["indicateurs"] = {
        "huile_totale_t": round(huile_tot, 2),
        **{f"huile_{q}_t": round(float(df[f"huile_{q}_t"].sum()), 2) for q in Q},
        "olives_stockees_total_t": round(float(df["olives_stockees_t"].sum()), 2),
        "olives_non_traitees_t": round(sum(val(U[s, t]) for s in S_ids for t in T), 2),
        "lignes_lancees_total": int(df["lignes_lancees"].sum()),
        "nb_huileries": len(S_ids),
        "cout_production_dt": round(cout.getValue(), 2),
        "valeur_huile_dt": round(valeur_huile.getValue(), 2),
    }
    metrics["hypotheses"] = [
        "w entier (PLM), borne = min(nb_lignes, lignes_max de M4)",
        "olives stockees 1 semaine max, stock final nul",
        "olives_stockees_t = olives mises en stock la semaine t",
        "variable d'ecart: olives non traitees penalisees (penalite_olive_perdue_dt_t)",
        f"valorisation de l'huile par mapping qualite->produit {MAPPING_QUALITE_PRODUIT}",
        "objectif = cout - valeur de l'huile (negatif si rentable)",
    ]
    _write_outputs(out_dir, df, metrics)
    print(f"[M3] {metrics['statut']} | huile={huile_tot:.1f} t | "
          f"vars={m.NumVars} contraintes={m.NumConstrs}")
    return metrics


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenario", default="reference")
    ap.add_argument("--data", default=str(REPO_ROOT / "data"))
    args = ap.parse_args()
    base = REPO_ROOT / "outputs" / args.scenario          # entrees : outputs/<scenario>/...
    sortie = base / Path(__file__).resolve().parent.name  # sorties : outputs/<scenario>/m3_production/
    run(args.data, base, sortie, {"OutputFlag": 0})