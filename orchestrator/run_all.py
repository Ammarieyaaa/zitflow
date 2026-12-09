"""Orchestrateur de ZitFlow : lance la chaîne M1 -> M9 (partie G2).

Usage : python -m orchestrator.run_all reference
   ou : python orchestrator/run_all.py reference

Boucle 1 (pénurie) : manque > 0 dans M7 -> budget d'ouverture +10 %, relance depuis M1 (3 passes max).
Boucle 2 (main-d'œuvre) : postes non couverts dans M4 -> M3 relit lignes_max, puis M4 (3 passes max).
Un module infaisable arrête la chaîne proprement. Un mock ne déclenche jamais de boucle.

Responsable : Membre 7 (tâche commune 7), aidé par le Membre 8 pour les boucles.
"""
from __future__ import annotations

import importlib
import shutil
import sys
import time
import traceback
from pathlib import Path

import pandas as pd

RACINE = Path(__file__).resolve().parent.parent
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from common.contract import MODULES  # noqa: E402
from common.io import OUTPUTS_DIR, dossier_mock, dossier_module, load_params, log, read_metrics  # noqa: E402

ORDRE = ["M1", "M2", "M3", "M4", "M5", "M6", "M7", "M8", "M9"]  # partie G3
NB_ESSAIS_MAX = 3   # boucles 1 et 2
FACTEUR_BUDGET = 1.10  # boucle 1 : budget +10 % (partie A2)
TOL_T = 1e-6        # en dessous, un manque est du bruit numérique


class ChaineArretee(Exception):
    """Un module est infaisable : on n'enchaîne pas la suite sur des sorties vides."""


def copier_mock(code: str, scenario: str) -> None:
    """Copie mocks/<mX_nom>/* vers outputs/<scenario>/<mX_nom>/."""
    cible = dossier_module(code, scenario)
    cible.mkdir(parents=True, exist_ok=True)
    for f in dossier_mock(code).iterdir():
        shutil.copy2(f, cible / f.name)


def run_module(code: str, scenario: str, params: dict) -> dict:
    """Lance run() d'un module. Remplace par le mock si le module n'est pas encore codé."""
    debut = time.perf_counter()
    etat = {"module": code, "statut": None, "temps_s": 0.0, "objectif": None, "remarque": ""}
    try:
        optimizer = importlib.import_module(f"modules.{MODULES[code]}.optimizer")
        optimizer.run(scenario=scenario, params=dict(params))
    except NotImplementedError:
        copier_mock(code, scenario)
        etat["statut"] = "mock"
    except Exception as e:  # un module qui plante ne doit pas bloquer les autres
        log.error("%s a levé une erreur : %s", code, e)
        traceback.print_exc()
        copier_mock(code, scenario)
        etat["statut"] = "mock"
        etat["remarque"] = f"ERREUR : {type(e).__name__} (mock utilisé)"
    etat["temps_s"] = time.perf_counter() - debut
    m = read_metrics(code, scenario)
    if m is None:
        etat["remarque"] = (etat["remarque"] + " metrics.json absent").strip()
    else:
        if etat["statut"] is None:
            etat["statut"] = m.get("statut")
        etat["objectif"] = m.get("objectif")
    return etat


def _lire_sortie(code: str, fichier: str, scenario: str):
    chemin = dossier_module(code, scenario) / fichier
    return pd.read_csv(chemin) if chemin.exists() else None


def manque_total(scenario: str) -> float:
    """Somme de manques.csv (M7) : > 0 déclenche la boucle 1."""
    df = _lire_sortie("M7", "manques.csv", scenario)
    return 0.0 if df is None or df.empty else float(df["manque_t"].sum())


def postes_non_couverts(scenario: str) -> float:
    """Somme de personnel.csv (M4) : > 0 déclenche la boucle 2."""
    df = _lire_sortie("M4", "personnel.csv", scenario)
    return 0.0 if df is None or df.empty else float(df["postes_non_couverts"].sum())


def run_chain(scenario: str = "reference", params: dict | None = None) -> list[dict]:
    """Lance toute la chaîne avec ses deux boucles et renvoie l'état de chaque module (M1 à M9)."""
    # TODO (Membre 5) : params = appliquer_scenario(scenario)
    params = dict(params) if params else load_params()
    dossier = OUTPUTS_DIR / scenario
    if dossier.exists():
        shutil.rmtree(dossier)  # on repart de zéro pour ne pas mélanger deux exécutions
    dossier.mkdir(parents=True)

    etats: dict[str, dict] = {}
    essais = {c: 0 for c in ORDRE}

    def lancer(code: str) -> dict:
        etat = run_module(code, scenario, params)
        essais[code] += 1
        etats[code] = etat
        if etat["statut"] == "infaisable":
            raise ChaineArretee(code)
        return etat

    try:
        for passe1 in range(1, NB_ESSAIS_MAX + 1):          # ---- boucle 1
            # M3 ne doit pas relire un lignes_max d'une passe précédente (huileries différentes)
            shutil.rmtree(dossier_module("M4", scenario), ignore_errors=True)
            lancer("M1")
            lancer("M2")
            for passe2 in range(1, NB_ESSAIS_MAX + 1):      # ---- boucle 2
                lancer("M3")
                lancer("M4")
                if etats["M4"]["statut"] == "mock" or postes_non_couverts(scenario) <= TOL_T:
                    break
                log.warning("Boucle 2 (passe %d/%d) : %.0f poste(s) non couvert(s), M3 relancé avec lignes_max.",
                            passe2, NB_ESSAIS_MAX, postes_non_couverts(scenario))
            for code in ("M5", "M6", "M7"):
                lancer(code)
            manque = manque_total(scenario)
            if etats["M7"]["statut"] == "mock" or manque <= TOL_T:
                break
            if passe1 == NB_ESSAIS_MAX:
                log.warning("Boucle 1 : %.1f t de manque restent après %d passes.", manque, NB_ESSAIS_MAX)
                break
            params["budget_ouverture_dt"] *= FACTEUR_BUDGET
            log.warning("Boucle 1 (passe %d/%d) : manque de %.1f t, budget porté à %.0f DT, relance depuis M1.",
                        passe1, NB_ESSAIS_MAX, manque, params["budget_ouverture_dt"])
        lancer("M8")
        lancer("M9")
    except ChaineArretee as arret:
        log.error("%s est infaisable : chaîne arrêtée, les modules suivants ne sont pas lancés.", arret)

    for code in ORDRE:
        if code not in etats:
            etats[code] = {"module": code, "statut": "non lancé", "temps_s": 0.0, "objectif": None,
                           "remarque": "chaîne arrêtée"}
        elif essais[code] > 1:
            etats[code]["remarque"] = (etats[code]["remarque"] + f" lancé {essais[code]} fois").strip()
    return [etats[c] for c in ORDRE]


def afficher(etats: list[dict]) -> None:
    print()
    print(f"{'Module':<8}{'Statut':<12}{'Temps (s)':>10}  {'Objectif':>18}  Remarque")
    print("-" * 70)
    for e in etats:
        obj = "-" if e["objectif"] is None else f"{e['objectif']:,.2f}".replace(",", " ")
        print(f"{e['module']:<8}{str(e['statut']):<12}{e['temps_s']:>10.2f}  {obj:>18}  {e['remarque']}")
    nb_mock = sum(e["statut"] == "mock" for e in etats)
    print("-" * 70)
    print(f"{9 - nb_mock} module(s) réel(s), {nb_mock} mock(s).")


def main() -> int:
    scenario = sys.argv[1] if len(sys.argv) > 1 else "reference"
    debut = time.perf_counter()
    etats = run_chain(scenario)
    afficher(etats)
    print(f"Chaîne « {scenario} » terminée en {time.perf_counter() - debut:.1f} s -> outputs/{scenario}/")
    return 1 if any(e["statut"] in ("infaisable", "non lancé") for e in etats) else 0


if __name__ == "__main__":
    sys.exit(main())