"""Entrées/sorties communes de ZitFlow.

FICHIER PARTAGÉ : ne pas modifier sans issue.

Fonctions principales :
- load_params()                         -> dict de data/parametres.json
- read_data(fichier)                    -> DataFrame d'un fichier de data/
- read_input(fichier, scenario)         -> sortie d'un autre module (outputs/<scenario>/ sinon mocks/)
- write_output(df, fichier, ...)        -> écrit une sortie après vérification du contrat
- write_metrics(...)                    -> écrit metrics.json au format de la partie B5
- distance_km(lat1, lon1, lat2, lon2)   -> haversine × facteur_detour (partie C4)
- prix_vente(id_produit, id_format, id_marche) -> prix de vente en DT/t (règle de prix_marches.csv)
- parametrer_gurobi(model, params), statut_gurobi(model) -> aides gurobipy (partie B4)
"""
from __future__ import annotations

import json
import logging
import math
from functools import lru_cache
from pathlib import Path

import pandas as pd

from common.contract import (CLES_METRICS, CONTRACT, MODULES, PRODUCER, STATUT_MOCK, STATUTS,
                             check_columns)

RACINE = Path(__file__).resolve().parent.parent
DATA_DIR = RACINE / "data"
MOCKS_DIR = RACINE / "mocks"
OUTPUTS_DIR = RACINE / "outputs"

log = logging.getLogger("zitflow")
if not log.handlers:
    _h = logging.StreamHandler()
    _h.setFormatter(logging.Formatter("[%(levelname)s] %(message)s"))
    log.addHandler(_h)
    log.setLevel(logging.INFO)


# ---------------------------------------------------------------------------
# Paramètres et données de référence
# ---------------------------------------------------------------------------
def load_params(chemin: str | Path | None = None) -> dict:
    """Charge data/parametres.json (ou le fichier indiqué). Renvoie une copie modifiable."""
    chemin = Path(chemin) if chemin else DATA_DIR / "parametres.json"
    with open(chemin, encoding="utf-8") as f:
        return json.load(f)


def read_data(fichier: str, data_dir: str | Path | None = None) -> pd.DataFrame:
    """Lit un fichier de données de référence (data/zones.csv, data/marches.csv...)."""
    chemin = Path(data_dir or DATA_DIR) / fichier
    if not chemin.exists():
        raise FileNotFoundError(f"{chemin} introuvable : lancez d'abord « python data/make_data.py ».")
    return pd.read_csv(chemin, encoding="utf-8")


# ---------------------------------------------------------------------------
# Sorties des modules
# ---------------------------------------------------------------------------
def dossier_module(code_module: str, scenario: str = "reference") -> Path:
    """Dossier de sortie d'un module : outputs/<scenario>/<mX_nom>/."""
    return OUTPUTS_DIR / scenario / MODULES[code_module]


def dossier_mock(code_module: str) -> Path:
    """Dossier des faux fichiers d'un module : mocks/<mX_nom>/."""
    return MOCKS_DIR / MODULES[code_module]


def read_input(fichier: str, scenario: str = "reference") -> pd.DataFrame:
    """Lit la sortie d'un autre module.

    Cherche d'abord outputs/<scenario>/<module producteur>/<fichier> ;
    s'il n'existe pas, lit mocks/<module producteur>/<fichier> et le signale dans le log.
    """
    if fichier not in PRODUCER:
        raise KeyError(f"« {fichier} » n'est pas un fichier du contrat (partie D).")
    module = PRODUCER[fichier]
    vrai = dossier_module(module, scenario) / fichier
    if vrai.exists():
        df = pd.read_csv(vrai, encoding="utf-8")
        log.info("%s lu dans %s", fichier, vrai.relative_to(RACINE))
    else:
        faux = dossier_mock(module) / fichier
        df = pd.read_csv(faux, encoding="utf-8")
        log.warning("%s absent de outputs/%s/ : lecture du MOCK %s", fichier, scenario, faux.relative_to(RACINE))
    check_columns(df, fichier)
    return df


def write_output(df: pd.DataFrame, fichier: str, out_dir: str | Path | None = None,
                 scenario: str = "reference") -> Path:
    """Écrit une sortie du contrat après avoir vérifié ses colonnes.

    Par défaut, écrit dans outputs/<scenario>/<module producteur>/.
    Un DataFrame vide avec les bonnes colonnes est accepté (cas infaisable).
    """
    if fichier not in CONTRACT:
        raise KeyError(f"« {fichier} » n'est pas un fichier du contrat (partie D).")
    check_columns(df, fichier)
    dossier = Path(out_dir) if out_dir else dossier_module(PRODUCER[fichier], scenario)
    dossier.mkdir(parents=True, exist_ok=True)
    chemin = dossier / fichier
    df.to_csv(chemin, index=False, encoding="utf-8", lineterminator="\n")
    log.info("%s écrit (%d lignes)", chemin.relative_to(RACINE) if chemin.is_relative_to(RACINE) else chemin,
             len(df))
    return chemin


def vide(fichier: str) -> pd.DataFrame:
    """DataFrame vide avec les colonnes du contrat (à écrire si le modèle est infaisable)."""
    return pd.DataFrame(columns=CONTRACT[fichier])


def write_metrics(module: str, statut: str, objectif: float | None, temps_resolution_s: float,
                  nb_variables: int, nb_contraintes: int, indicateurs: dict | None = None,
                  hypotheses: list[str] | None = None, out_dir: str | Path | None = None,
                  scenario: str = "reference") -> dict:
    """Écrit metrics.json au format exact de la partie B5 et renvoie le dictionnaire.

    À appeler TOUJOURS, même si le modèle est infaisable (statut « infaisable », objectif None).
    """
    if module not in MODULES:
        raise ValueError(f"Module inconnu : {module} (attendu M1 à M9).")
    if statut not in STATUTS | {STATUT_MOCK}:
        raise ValueError(f"Statut « {statut} » invalide : optimal, faisable ou infaisable.")
    metrics = {
        "module": module,
        "statut": statut,
        "objectif": None if objectif is None else float(objectif),
        "temps_resolution_s": round(float(temps_resolution_s), 3),
        "nb_variables": int(nb_variables),
        "nb_contraintes": int(nb_contraintes),
        "indicateurs": indicateurs or {},
        "hypotheses": hypotheses or [],
    }
    assert list(metrics) == CLES_METRICS
    dossier = Path(out_dir) if out_dir else dossier_module(module, scenario)
    dossier.mkdir(parents=True, exist_ok=True)
    with open(dossier / "metrics.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(metrics, f, ensure_ascii=False, indent=2)
    return metrics


def read_metrics(module: str, scenario: str = "reference") -> dict | None:
    """Lit outputs/<scenario>/<module>/metrics.json, ou None s'il n'existe pas."""
    chemin = dossier_module(module, scenario) / "metrics.json"
    if not chemin.exists():
        return None
    with open(chemin, encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# Distances (partie C4)
# ---------------------------------------------------------------------------
RAYON_TERRE_KM = 6371.0


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Distance à vol d'oiseau (km). Les coordonnées sont en degrés, converties en radians ici."""
    p1, l1, p2, l2 = map(math.radians, (lat1, lon1, lat2, lon2))
    a = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin((l2 - l1) / 2) ** 2
    return 2 * RAYON_TERRE_KM * math.asin(math.sqrt(a))


def distance_km(lat1: float, lon1: float, lat2: float, lon2: float,
                facteur_detour: float | None = None) -> float:
    """Distance routière (km) = haversine × facteur_detour (1,3 dans parametres.json)."""
    if facteur_detour is None:
        facteur_detour = load_params()["facteur_detour"]
    return haversine_km(lat1, lon1, lat2, lon2) * facteur_detour


# ---------------------------------------------------------------------------
# Prix de vente (décision du groupe : prix_marches.csv + prix vrac du produit)
# ---------------------------------------------------------------------------
@lru_cache(maxsize=1)
def _tables_prix() -> tuple[dict, dict, dict]:
    marches = read_data("marches.csv").set_index("id_marche")
    prix_cond = {(r.id_marche, r.id_format): float(r.prix_dt_t)
                 for r in read_data("prix_marches.csv").itertuples()}
    prix_vrac = read_data("produits.csv").set_index("id_produit")["prix_vrac_dt_t"].astype(float).to_dict()
    acces = {m: (set(str(r.formats).split(";")), set(str(r.produits).split(";")))
             for m, r in marches.iterrows()}
    return prix_cond, prix_vrac, acces


def vente_autorisee(id_produit: str, id_format: str, id_marche: str) -> bool:
    """Vrai si le marché accepte ce produit et ce format (marches.csv)."""
    _, _, acces = _tables_prix()
    if id_marche not in acces:
        return False
    formats, produits = acces[id_marche]
    return id_format in formats and id_produit in produits


def prix_vente(id_produit: str, id_format: str, id_marche: str) -> float:
    """Prix de vente (DT/t) d'un produit, dans un format, sur un marché.

    Règle : vrac (VR) -> prix_vrac_dt_t du produit (produits.csv) ;
            BT ou BD  -> prix_dt_t de prix_marches.csv pour (marché, format).
    Lève ValueError si le marché n'accepte pas ce produit ou ce format.
    """
    if not vente_autorisee(id_produit, id_format, id_marche):
        raise ValueError(f"Le marché {id_marche} n'accepte pas {id_produit} en {id_format} (marches.csv).")
    prix_cond, prix_vrac, _ = _tables_prix()
    if id_format == "VR":
        return prix_vrac[id_produit]
    if (id_marche, id_format) not in prix_cond:
        raise ValueError(f"Aucun prix pour {id_marche}/{id_format} dans prix_marches.csv.")
    return prix_cond[(id_marche, id_format)]


# ---------------------------------------------------------------------------
# Aides gurobipy (partie B4)
# ---------------------------------------------------------------------------
def parametrer_gurobi(model, params: dict) -> None:
    """TimeLimit, MIPGap et OutputFlag = 0, depuis parametres.json."""
    model.Params.TimeLimit = params["gurobi_time_limit"]
    model.Params.MIPGap = params["gurobi_mip_gap"]
    model.Params.OutputFlag = 0


def statut_gurobi(model) -> str:
    """Traduit le statut Gurobi en « optimal », « faisable » ou « infaisable »."""
    from gurobipy import GRB

    if model.Status == GRB.OPTIMAL:
        return "optimal"
    if model.SolCount > 0:
        return "faisable"
    return "infaisable"
