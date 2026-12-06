"""M5 – Mélange des huiles (PL).

Responsable : Membre 5 (May)
Type        : Programme linéaire (PL, variables continues)
Entrées     : production.csv (M3), data/qualites.csv, data/produits.csv,
              data/sites_candidats.csv, data/parametres.json
Sorties     : melange.csv, produits_finis.csv, metrics.json
              -> outputs/<scenario>/m5_melange/ (ou out_dir si précisé)

Lancer seul : python -m modules.m5_melange.optimizer
Signatures  :
  - Convention du groupe : run(scenario="reference", params=None) -> dict
  - Compatible aussi avec : run(data_dir, inputs_dir, out_dir, params=None) -> dict
"""
from __future__ import annotations

import importlib.util
import time
from pathlib import Path

import gurobipy as gp
import pandas as pd
from gurobipy import GRB

from common.io import (
    DATA_DIR,
    MOCKS_DIR,
    OUTPUTS_DIR,
    distance_km as _common_distance_km,
    load_params,
    vide,
    write_metrics,
    write_output,
)

MODULE = "M5"
SORTIES = ["melange.csv", "produits_finis.csv"]

# Seuil numérique pour filtrer le bruit d'arrondi du solveur (tolérance numérique nommée)
TOL = 1e-6

# Réglages Gurobi par défaut (surchargés par parametres.json / params)
DEFAULT_TIME_LIMIT = 60
DEFAULT_MIP_GAP = 0.02
DEFAULT_OUTPUT_FLAG = 0


def _importer_distance_km(data_dir: Path):
    """Importe la fonction distance_km depuis data/utils.py (via importlib) avec repli sur common.io."""
    utils_path = data_dir / "utils.py"
    if utils_path.is_file():
        spec = importlib.util.spec_from_file_location("zitflow_data_utils", utils_path)
        if spec and spec.loader:
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            if hasattr(mod, "distance_km"):
                return mod.distance_km
    return _common_distance_km


def _preparer_offre_huile(production: pd.DataFrame, qualites: pd.DataFrame) -> dict[tuple[str, str, int], float]:
    """Transforme les colonnes huile_<Q>_t de production.csv en dictionnaire H[s, q, t] via pandas.melt."""
    if production.empty:
        return {}

    id_qualites = [str(q) for q in qualites["id_qualite"].tolist()]
    cols_huile = [f"huile_{q}_t" for q in id_qualites]
    manquantes = [c for c in ["id_site", "semaine", *cols_huile] if c not in production.columns]
    if manquantes:
        raise ValueError(f"Colonne(s) manquante(s) dans production.csv : {', '.join(manquantes)}")
    if production[["id_site", "semaine", *cols_huile]].isna().any().any():
        raise ValueError("production.csv contient des cases vides.")

    # Passage du format large (une colonne par qualité) au format long (une ligne par s, t, q)
    melted = pd.melt(
        production,
        id_vars=["id_site", "semaine"],
        value_vars=cols_huile,
        var_name="col_qualite",
        value_name="huile_t",
    )
    correspondance = {f"huile_{q}_t": q for q in id_qualites}
    melted["id_qualite"] = melted["col_qualite"].map(correspondance)
    melted["semaine"] = melted["semaine"].astype(int)
    melted["huile_t"] = pd.to_numeric(melted["huile_t"], errors="raise").astype(float)

    offre: dict[tuple[str, str, int], float] = {}
    for row in melted.itertuples(index=False):
        cle = (str(row.id_site), str(row.id_qualite), int(row.semaine))
        offre[cle] = offre.get(cle, 0.0) + float(row.huile_t)
    return offre


def charger_donnees(
    data_dir: Path | None = None,
    inputs_dir: Path | None = None,
    scenario: str = "reference",
    params: dict | None = None,
) -> tuple[dict | None, list[str], str | None]:
    """Charge toutes les données d'entrée de M5 sans rien coder en dur.

    Renvoie (donnees, hypotheses, erreur).
    Si une entrée est absente, vide ou illisible, donnees vaut None et erreur explique la cause.
    """
    dossier_data = Path(data_dir) if data_dir is not None else DATA_DIR
    hypotheses: list[str] = []

    try:
        qualites = pd.read_csv(dossier_data / "qualites.csv", encoding="utf-8")
        produits = pd.read_csv(dossier_data / "produits.csv", encoding="utf-8")
        sites = pd.read_csv(dossier_data / "sites_candidats.csv", encoding="utf-8")
    except Exception as exc:
        return None, hypotheses, f"Impossible de lire les données de référence dans {dossier_data} : {exc}"

    # Lecture de production.csv : vraie sortie de M3 si disponible, sinon mock
    chemin_prod: Path | None = None
    if inputs_dir is not None:
        base_in = Path(inputs_dir)
        candidats = [
            (base_in / "production.csv", f"Source production.csv : {base_in / 'production.csv'}"),
            (base_in / "m3_production" / "production.csv", f"Source production.csv : {base_in / 'm3_production' / 'production.csv'}"),
        ]
        for chemin, note in candidats:
            if chemin.is_file():
                chemin_prod = chemin
                hypotheses.append(note)
                break
        if chemin_prod is None:
            return None, hypotheses, f"Fichier production.csv introuvable dans {base_in}."
    else:
        vrai_prod = OUTPUTS_DIR / scenario / "m3_production" / "production.csv"
        mock_prod = MOCKS_DIR / "m3_production" / "production.csv"
        if vrai_prod.is_file():
            chemin_prod = vrai_prod
            hypotheses.append(f"Source production.csv : sortie M3 réelle ({vrai_prod.name}, scénario « {scenario} »).")
        elif mock_prod.is_file():
            chemin_prod = mock_prod
            hypotheses.append(f"Source production.csv : fichier simulé mock ({mock_prod.relative_to(MOCKS_DIR.parent)}).")
        else:
            return None, hypotheses, "Aucun fichier production.csv trouvé (ni sortie M3 ni mock)."

    try:
        production = pd.read_csv(chemin_prod, encoding="utf-8")
    except pd.errors.EmptyDataError:
        return None, hypotheses, f"Fichier {chemin_prod.name} vide (aucun en-tête)."
    except Exception as exc:
        return None, hypotheses, f"Impossible de lire {chemin_prod.name} : {exc}"

    if production.empty:
        return None, hypotheses, f"Fichier {chemin_prod.name} sans aucune ligne de production."

    # Vérification des colonnes et préparation de l'offre d'huile via melt
    try:
        offre_huile = _preparer_offre_huile(production, qualites)
    except Exception as exc:
        return None, hypotheses, str(exc)

    # Calcul des distances routières δ_s de chaque huilerie active vers l'usine
    if params is None:
        params = load_params(dossier_data / "parametres.json")
    usine = str(params["usine"])
    facteur_detour = float(params["facteur_detour"])
    distance_km = _importer_distance_km(dossier_data)

    sites_idx = sites.set_index("id_site")
    if usine not in sites_idx.index:
        return None, hypotheses, f"Site usine « {usine} » introuvable dans sites_candidats.csv."
    lat_u = float(sites_idx.at[usine, "lat"])
    lon_u = float(sites_idx.at[usine, "lon"])

    sites_actifs = sorted({str(s) for s in production["id_site"].unique()})
    distances_usine: dict[str, float] = {}
    for s in sites_actifs:
        if s == usine:
            distances_usine[s] = 0.0
        elif s in sites_idx.index:
            lat_s = float(sites_idx.at[s, "lat"])
            lon_s = float(sites_idx.at[s, "lon"])
            distances_usine[s] = float(distance_km(lat_s, lon_s, lat_u, lon_u, facteur_detour=facteur_detour))
        else:
            return None, hypotheses, f"Site « {s} » présent dans production.csv mais absent de sites_candidats.csv."

    hypotheses.append(f"Usine de mélange : {usine} (distance delta = 0 km sur place).")

    donnees = {
        "production": production,
        "offre_huile": offre_huile,
        "qualites": qualites,
        "produits": produits,
        "distances_usine": distances_usine,
    }
    return donnees, hypotheses, None


def _appliquer_parametres_gurobi(model: gp.Model, params: dict) -> None:
    """Applique OutputFlag, TimeLimit et MIPGap à Gurobi depuis params."""
    time_limit = float(params.get("TimeLimit", params.get("gurobi_time_limit", DEFAULT_TIME_LIMIT)))
    mip_gap = float(params.get("MIPGap", params.get("gurobi_mip_gap", DEFAULT_MIP_GAP)))
    output_flag = int(params.get("OutputFlag", DEFAULT_OUTPUT_FLAG))
    model.Params.OutputFlag = output_flag
    model.Params.TimeLimit = time_limit
    model.Params.MIPGap = mip_gap


def construire_modele(donnees: dict, params: dict) -> tuple[gp.Model, gp.tupledict, dict]:
    """Construit le modèle PL Gurobi de M5.

    Variables continues : x[s, q, p, t] >= 0 (tonnes de qualité q du site s dans le produit p la semaine t).
    Objectif            : Max Σ (π_p - c * δ_s) * x[s, q, p, t]
    Contrainte (1)      : ∀(s,q,t), Σ_p x[s, q, p, t] <= H[s, q, t]
    Contrainte (2)      : ∀(p,t),   Σ_{s,q} a_q * x[s, q, p, t] <= A_p * Σ_{s,q} x[s, q, p, t]
    """
    production: pd.DataFrame = donnees["production"]
    qualites: pd.DataFrame = donnees["qualites"]
    produits: pd.DataFrame = donnees["produits"]
    distances: dict[str, float] = donnees["distances_usine"]

    offre = donnees.get("offre_huile")
    if offre is None:
        offre = _preparer_offre_huile(production, qualites)

    # Ensembles lus dynamiquement depuis les données
    S = sorted({str(s) for s in production["id_site"].unique()})
    Q = [str(q) for q in qualites["id_qualite"].tolist()]
    P = [str(p) for p in produits["id_produit"].tolist()]
    T = sorted({int(t) for t in production["semaine"].unique()})

    # Paramètres métier lus depuis les DataFrames et params
    a = {str(r.id_qualite): float(r.acidite_pct) for r in qualites.itertuples(index=False)}
    A = {str(r.id_produit): float(r.acidite_max_pct) for r in produits.itertuples(index=False)}
    surcharges_acidite = params.get("acidite_max_pct") or {}
    for p, val in surcharges_acidite.items():
        if str(p) in A:
            A[str(p)] = float(val)
    pi = {str(r.id_produit): float(r.prix_vrac_dt_t) for r in produits.itertuples(index=False)}
    delta = {s: float(distances[s]) for s in S}
    c = float(params["cout_tkm_huile"])

    m = gp.Model("M5_Melange")
    _appliquer_parametres_gurobi(m, params)

    # Variables x[s, q, p, t] >= 0 (aucune variable entière)
    x = m.addVars(S, Q, P, T, lb=0.0, vtype=GRB.CONTINUOUS, name="x")

    # Objectif : maximiser la valeur nette (recette vrac - coût de transport de l'huile vers l'usine)
    m.setObjective(
        gp.quicksum((pi[p] - c * delta[s]) * x[s, q, p, t] for s in S for q in Q for p in P for t in T),
        GRB.MAXIMIZE,
    )

    # Contrainte (1) : disponibilité d'huile par site, qualité et semaine
    for s in S:
        for q in Q:
            for t in T:
                m.addConstr(
                    gp.quicksum(x[s, q, p, t] for p in P) <= offre.get((s, q, t), 0.0),
                    name=f"dispo_{s}_{q}_t{t}",
                )

    # Contrainte (2) : acidité moyenne pondérée <= acidité max du produit (forme linéaire, par produit et semaine)
    for p in P:
        for t in T:
            m.addConstr(
                gp.quicksum((a[q] - A[p]) * x[s, q, p, t] for s in S for q in Q) <= 0.0,
                name=f"acidite_{p}_t{t}",
            )

    m.update()
    meta = {"S": S, "Q": Q, "P": P, "T": T, "a": a, "A": A, "pi": pi, "delta": delta, "c": c}
    return m, x, meta


def _sorties_vides() -> dict[str, pd.DataFrame]:
    """Renvoie les deux DataFrames vides avec les colonnes exactes du contrat."""
    return {fichier: vide(fichier) for fichier in SORTIES}


def resoudre(donnees: dict, params: dict | None = None) -> dict:
    """Construit et résout le modèle PL M5 sur des données déjà chargées.

    Renvoie un dictionnaire contenant :
    statut, objectif, nb_variables, nb_contraintes, indicateurs, sorties.
    """
    if params is None:
        params = load_params()

    production: pd.DataFrame = donnees.get("production", pd.DataFrame())
    if production is None or production.empty:
        return {
            "statut": "infaisable",
            "objectif": None,
            "nb_variables": 0,
            "nb_contraintes": 0,
            "indicateurs": {},
            "sorties": _sorties_vides(),
        }

    m, x, meta = construire_modele(donnees, params)
    nb_var = int(m.NumVars)
    nb_con = int(m.NumConstrs)

    m.optimize()

    if m.Status == GRB.OPTIMAL:
        statut = "optimal"
    elif m.SolCount > 0:
        statut = "faisable"
    else:
        statut = "infaisable"

    if m.SolCount == 0:
        return {
            "statut": statut,
            "objectif": None,
            "nb_variables": nb_var,
            "nb_contraintes": nb_con,
            "indicateurs": {},
            "sorties": _sorties_vides(),
        }

    S, Q, P, T = meta["S"], meta["Q"], meta["P"], meta["T"]
    a, pi, delta, c = meta["a"], meta["pi"], meta["delta"], meta["c"]

    # Construction de melange.csv (uniquement les flux > TOL pour éviter le bruit numérique)
    lignes_melange = []
    for t in T:
        for s in S:
            for q in Q:
                for p in P:
                    val = float(x[s, q, p, t].X)
                    if val > TOL:
                        lignes_melange.append((s, q, p, t, round(val, 8)))

    df_melange = pd.DataFrame(
        lignes_melange,
        columns=["id_site", "id_qualite", "id_produit", "semaine", "quantite_t"],
    )

    # Construction de produits_finis.csv (chaque couple (produit, semaine), même si volume = 0)
    lignes_finis = []
    vol_par_produit = {p: 0.0 for p in P}
    valeur_brute = 0.0
    cout_transport = 0.0

    for t in T:
        for p in P:
            vol_pt = 0.0
            somme_acidite = 0.0
            for s in S:
                for q in Q:
                    val = float(x[s, q, p, t].X)
                    if val > TOL:
                        vol_pt += val
                        somme_acidite += a[q] * val
                        valeur_brute += pi[p] * val
                        cout_transport += c * delta[s] * val
            if vol_pt > TOL:
                acid_pt = somme_acidite / vol_pt
                vol_par_produit[p] += vol_pt
                lignes_finis.append((p, t, round(vol_pt, 8), round(acid_pt, 8)))
            else:
                lignes_finis.append((p, t, 0.0, 0.0))

    df_finis = pd.DataFrame(
        lignes_finis,
        columns=["id_produit", "semaine", "volume_t", "acidite_pct"],
    )

    volume_total = sum(vol_par_produit.values())
    vol_ev = vol_par_produit.get("EV", 0.0)
    vol_v = vol_par_produit.get("V", 0.0)
    vol_vc = vol_par_produit.get("VC", 0.0)
    part_ev_pct = (100.0 * vol_ev / volume_total) if volume_total > TOL else 0.0

    indicateurs = {
        "volume_EV_t": round(vol_ev, 3),
        "volume_V_t": round(vol_v, 3),
        "volume_VC_t": round(vol_vc, 3),
        "part_EV_pct": round(part_ev_pct, 2),
        "valeur_brute_dt": round(valeur_brute, 2),
        "cout_transport_huile_dt": round(cout_transport, 2),
    }

    return {
        "statut": statut,
        "objectif": float(m.ObjVal),
        "nb_variables": nb_var,
        "nb_contraintes": nb_con,
        "indicateurs": indicateurs,
        "sorties": {
            "melange.csv": df_melange,
            "produits_finis.csv": df_finis,
        },
    }


def ecrire_sorties(
    sorties: dict[str, pd.DataFrame],
    out_dir: str | Path | None = None,
    scenario: str = "reference",
) -> None:
    """Écrit melange.csv et produits_finis.csv en respectant le contrat de colonnes."""
    for fichier in SORTIES:
        df = sorties.get(fichier, vide(fichier))
        write_output(df, fichier, out_dir=out_dir, scenario=scenario)


def ecrire_metrics(
    out_dir: str | Path | None,
    metrics: dict,
    scenario: str = "reference",
) -> dict:
    """Point unique d'écriture de metrics.json pour M5 (format B5)."""
    return write_metrics(
        module=metrics["module"],
        statut=metrics["statut"],
        objectif=metrics["objectif"],
        temps_resolution_s=metrics["temps_resolution_s"],
        nb_variables=metrics["nb_variables"],
        nb_contraintes=metrics["nb_contraintes"],
        indicateurs=metrics.get("indicateurs", {}),
        hypotheses=metrics.get("hypotheses", []),
        out_dir=out_dir,
        scenario=scenario,
    )


def run(
    scenario: str | Path = "reference",
    params: dict | str | Path | None = None,
    out_dir: str | Path | None = None,
    params_b4: dict | None = None,
    *,
    data_dir: str | Path | None = None,
    inputs_dir: str | Path | None = None,
) -> dict:
    """Point d'entrée complet de M5 : charge, résout, écrit CSV et metrics.json.

    Supporte deux modes d'appel :
      1. Signature du groupe : run(scenario="reference", params=None)
      2. Signature B4 (PDF)  : run(data_dir, inputs_dir, out_dir, params=None)
    """
    debut = time.perf_counter()

    # Détection de la signature B4 positionnelle : run(data_dir, inputs_dir, out_dir, params)
    if out_dir is not None and not isinstance(params, dict):
        data_dir = scenario
        inputs_dir = params
        params = params_b4
        scenario_effectif = "reference"
    else:
        scenario_effectif = str(scenario)

    dossier_data = Path(data_dir) if data_dir is not None else None
    dossier_inputs = Path(inputs_dir) if inputs_dir is not None else None
    dossier_out = Path(out_dir) if out_dir is not None else None

    # Chargement des paramètres de base puis fusion avec les éventuelles surcharges
    try:
        chemin_params = (dossier_data / "parametres.json") if dossier_data is not None else None
        params_base = load_params(chemin_params)
    except Exception as exc:
        ecrire_sorties(_sorties_vides(), out_dir=dossier_out, scenario=scenario_effectif)
        return ecrire_metrics(
            dossier_out,
            {
                "module": MODULE,
                "statut": "infaisable",
                "objectif": None,
                "temps_resolution_s": time.perf_counter() - debut,
                "nb_variables": 0,
                "nb_contraintes": 0,
                "indicateurs": {},
                "hypotheses": [f"Erreur de lecture de parametres.json : {exc}"],
            },
            scenario=scenario_effectif,
        )

    params_effectifs = {**params_base, **(params or {})}

    donnees, hypotheses, erreur = charger_donnees(
        data_dir=dossier_data,
        inputs_dir=dossier_inputs,
        scenario=scenario_effectif,
        params=params_effectifs,
    )

    if donnees is None or erreur is not None:
        ecrire_sorties(_sorties_vides(), out_dir=dossier_out, scenario=scenario_effectif)
        return ecrire_metrics(
            dossier_out,
            {
                "module": MODULE,
                "statut": "infaisable",
                "objectif": None,
                "temps_resolution_s": time.perf_counter() - debut,
                "nb_variables": 0,
                "nb_contraintes": 0,
                "indicateurs": {},
                "hypotheses": hypotheses + ([erreur] if erreur else []),
            },
            scenario=scenario_effectif,
        )

    try:
        res = resoudre(donnees, params_effectifs)
    except Exception as exc:
        ecrire_sorties(_sorties_vides(), out_dir=dossier_out, scenario=scenario_effectif)
        return ecrire_metrics(
            dossier_out,
            {
                "module": MODULE,
                "statut": "infaisable",
                "objectif": None,
                "temps_resolution_s": time.perf_counter() - debut,
                "nb_variables": 0,
                "nb_contraintes": 0,
                "indicateurs": {},
                "hypotheses": hypotheses + [f"Erreur lors de la résolution : {exc}"],
            },
            scenario=scenario_effectif,
        )

    if res["statut"] == "infaisable":
        hypotheses.append("Modèle infaisable ou aucune solution trouvée.")

    ecrire_sorties(res["sorties"], out_dir=dossier_out, scenario=scenario_effectif)
    return ecrire_metrics(
        dossier_out,
        {
            "module": MODULE,
            "statut": res["statut"],
            "objectif": res["objectif"],
            "temps_resolution_s": time.perf_counter() - debut,
            "nb_variables": res["nb_variables"],
            "nb_contraintes": res["nb_contraintes"],
            "indicateurs": res["indicateurs"],
            "hypotheses": hypotheses,
        },
        scenario=scenario_effectif,
    )


if __name__ == "__main__":
    print(run())
