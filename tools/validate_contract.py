"""Validateur du contrat de données (version de base ; à enrichir par le Membre 3, tâche 3).

Usage : python tools/validate_contract.py <scenario>      (ex. : reference)

Vérifie, dans outputs/<scenario>/<mX_nom>/ :
- présence de chaque fichier du contrat (partie D) et de metrics.json ;
- colonnes exactes ; identifiants connus (partie B2) ; valeurs numériques >= 0 ; aucune case vide ;
- metrics.json complet (format B5).
Affiche « M5 : OK » ou « M7 : colonne recette_dt manquante ». Code de sortie 1 s'il y a une erreur.

TODO (Membre 3) : contrôler les types, la cohérence entre fichiers (ex. collecte -> huileries ouvertes),
les bilans (olives collectées + perdues = récolte), etc.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from common.contract import (CLES_METRICS, COLONNES_TEXTE, CONTRACT, IDENTIFIANTS, MODULES,  # noqa: E402,F401
                             PRODUCER, STATUT_MOCK, STATUTS, ContractError, check_columns)
from common.io import OUTPUTS_DIR, load_params  # noqa: E402

#1ere modif
from tools.coherence import charger_sorties, verifier_coherence, verifier_types  # noqa: E402

def identifiants_tournees(params: dict) -> set:
    return IDENTIFIANTS["id_client"] | {params["usine"]}


def verifier_fichier(df: pd.DataFrame, fichier: str, params: dict) -> list[str]:
    """Contrôles d'un DataFrame de sortie ; renvoie la liste des erreurs."""
    erreurs = []
    try:
        check_columns(df, fichier)
    except ContractError as e:
        return [str(e)]
    if df.isna().any().any():
        cols = [c for c in df.columns if df[c].isna().any()]
        erreurs.append(f"{fichier} : case(s) vide(s) dans {', '.join(cols)}")
    for col in df.columns:
        valeurs = df[col].dropna()
        if col in IDENTIFIANTS:
            inconnus = set(valeurs) - IDENTIFIANTS[col]
            if inconnus:
                erreurs.append(f"{fichier} : identifiant(s) inconnu(s) dans {col} : {sorted(map(str, inconnus))}")
        elif col in ("de", "vers"):
            inconnus = set(valeurs) - identifiants_tournees(params)
            if inconnus:
                erreurs.append(f"{fichier} : identifiant(s) inconnu(s) dans {col} : {sorted(inconnus)}")
        elif col == "id_camion":
            if not set(valeurs) <= set(range(1, params["camions"] + 1)):
                erreurs.append(f"{fichier} : id_camion hors de 1..{params['camions']}")
        if col not in COLONNES_TEXTE:
            num = pd.to_numeric(valeurs, errors="coerce")
            if num.isna().any():
                erreurs.append(f"{fichier} : valeur non numérique dans {col}")
            elif (num < 0).any():
                erreurs.append(f"{fichier} : valeur négative dans {col}")
    #2eme modif
    erreurs += verifier_types(df, fichier)

    return erreurs


def verifier_metrics(chemin: Path, code: str) -> tuple[list[str], list[str], dict | None]:
    """Renvoie (erreurs, avertissements, metrics)."""
    if not chemin.exists():
        return ["metrics.json manquant"], [], None
    try:
        m = json.loads(chemin.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        return [f"metrics.json illisible ({e})"], [], None
    erreurs, avert = [], []
    manquantes = [k for k in CLES_METRICS if k not in m]
    if manquantes:
        erreurs.append("metrics.json : clé(s) manquante(s) : " + ", ".join(manquantes))
    if m.get("module") != code:
        erreurs.append(f"metrics.json : module = {m.get('module')!r} (attendu {code!r})")
    statut = m.get("statut")
    if statut == STATUT_MOCK:
        avert.append("sortie FACTICE (mock) : module pas encore implémenté")
    elif statut not in STATUTS:
        erreurs.append(f"metrics.json : statut {statut!r} invalide (optimal, faisable ou infaisable)")
    if "indicateurs" in m and not isinstance(m["indicateurs"], dict):
        erreurs.append("metrics.json : indicateurs doit être un dictionnaire")
    if "hypotheses" in m and not isinstance(m["hypotheses"], list):
        erreurs.append("metrics.json : hypotheses doit être une liste")
    for cle in ("temps_resolution_s", "nb_variables", "nb_contraintes"):
        if cle in m:
            v = m[cle]
            if isinstance(v, bool) or not isinstance(v, (int, float)) or v < 0:
                erreurs.append(f"metrics.json : {cle} doit être un nombre >= 0")
    if "objectif" in m and statut in {"optimal", "faisable"}:
        obj = m["objectif"]
        if isinstance(obj, bool) or not isinstance(obj, (int, float)):
            erreurs.append("metrics.json : objectif doit être numérique quand le modèle est résolu")
    return erreurs, avert, m


def valider_module(code: str, dossier: Path, params: dict) -> tuple[list[str], list[str]]:
    erreurs, avert, m = verifier_metrics(dossier / "metrics.json", code)
    infaisable = m is not None and m.get("statut") == "infaisable"
    for fichier in [f for f, p in PRODUCER.items() if p == code]:
        chemin = dossier / fichier
        if not chemin.exists():
            erreurs.append(f"{fichier} manquant")
            continue
        try:
            df = pd.read_csv(chemin, encoding="utf-8")
        except pd.errors.EmptyDataError:
            erreurs.append(f"{fichier} est vide (même sans ligne, il faut l'en-tête)")
            continue
        if df.empty and not infaisable:
            avert.append(f"{fichier} n'a aucune ligne")
        erreurs += verifier_fichier(df, fichier, params)
    return erreurs, avert


def valider(scenario: str) -> int:
    params = load_params()
    base = OUTPUTS_DIR / scenario
    print(f"Validation du contrat pour outputs/{scenario}/")
    if not base.exists():
        print(f"ERREUR : outputs/{scenario}/ n'existe pas. Lancez : python -m orchestrator.run_all {scenario}")
        return 1
    nb_erreurs = 0
    for code, nom in MODULES.items():
        erreurs, avert = valider_module(code, base / nom, params)
        if erreurs:
            nb_erreurs += len(erreurs)
            for e in erreurs:
                print(f"{code} : {e}")
        else:
            print(f"{code} : OK" + (f" (attention : {'; '.join(avert)})" if avert else ""))

    sorties, fictifs = charger_sorties(base, PRODUCER, MODULES, STATUT_MOCK)
    err_coh, avert_coh, ignores = verifier_coherence(sorties, fictifs, params, scenario, RACINE / "data")
    print("Cohérence entre fichiers :")
    for e in err_coh:
        print(f"  ERREUR {e}")
    for a in avert_coh:
        print(f"  attention {a}")
    if ignores:
        print(f"  (contrôles ignorés, fichiers absents ou fictifs : {', '.join(ignores)})")
    nb_erreurs += len(err_coh)
    
    print("Résultat :", "OK" if nb_erreurs == 0 else f"{nb_erreurs} erreur(s)")
    return 1 if nb_erreurs else 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage : python tools/validate_contract.py <scenario>")
        sys.exit(2)
    sys.exit(valider(sys.argv[1]))
