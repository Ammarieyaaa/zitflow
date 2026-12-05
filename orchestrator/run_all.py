"""Orchestrateur de ZitFlow : lance la chaîne M1 -> M9 (partie G2).

Usage : python -m orchestrator.run_all reference
   ou : python orchestrator/run_all.py reference

Fonctionne dès le premier jour : si un module lève NotImplementedError (pas encore codé),
ses fichiers sont copiés depuis mocks/<mX_nom>/ vers outputs/<scenario>/<mX_nom>/
et son statut est « mock ».

Responsable : Membre 7 (tâche commune 7), aidé par le Membre 8 pour les boucles.
TODO (Membre 7) :
  1. Boucle 2 (main-d'œuvre) : après M4, si personnel.postes_non_couverts.sum() > 0,
     relancer M3 avec lignes_max (lu par M3 dans personnel.csv), puis M4 ; 3 fois au maximum.
  2. Boucle 1 (pénurie) : après M7, si manques.manque_t.sum() > 0, relancer M1 avec
     params["budget_ouverture_dt"] *= 1.10, puis toute la chaîne ; 3 fois au maximum.
  3. Arrêter proprement si un module est « infaisable », et l'indiquer.
  4. Appeler appliquer_scenario(scenario) du Membre 5 (tâche 5) à la place de load_params().
"""
from __future__ import annotations

import importlib
import shutil
import sys
import time
import traceback
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from common.contract import MODULES  # noqa: E402
from common.io import OUTPUTS_DIR, dossier_mock, dossier_module, load_params, log, read_metrics  # noqa: E402

ORDRE = ["M1", "M2", "M3", "M4", "M5", "M6", "M7", "M8", "M9"]  # partie G3
NB_ESSAIS_MAX = 3  # boucles 1 et 2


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


def run_chain(scenario: str = "reference", params: dict | None = None) -> list[dict]:
    """Lance toute la chaîne pour un scénario et renvoie l'état de chaque module."""
    # TODO (Membre 5 / Membre 7) : params = appliquer_scenario(scenario)
    params = dict(params) if params else load_params()
    dossier = OUTPUTS_DIR / scenario
    if dossier.exists():
        shutil.rmtree(dossier)  # on repart de zéro pour ne pas mélanger deux exécutions
    dossier.mkdir(parents=True)

    etats: dict[str, dict] = {}
    # Boucle 1 (pénurie) — TODO Membre 7 : for essai_boucle1 in range(NB_ESSAIS_MAX):
    for code in ("M1", "M2"):
        etats[code] = run_module(code, scenario, params)
    # Boucle 2 (main-d'œuvre) — TODO Membre 7 : for essai_boucle2 in range(NB_ESSAIS_MAX):
    for code in ("M3", "M4"):
        etats[code] = run_module(code, scenario, params)
    #     if personnel.postes_non_couverts.sum() == 0: break
    #     (sinon M3 relit lignes_max dans personnel.csv au tour suivant)
    for code in ("M5", "M6", "M7"):
        etats[code] = run_module(code, scenario, params)
    #     if manques.manque_t.sum() == 0: break
    #     params["budget_ouverture_dt"] *= 1.10   # boucle 1
    for code in ("M8", "M9"):
        etats[code] = run_module(code, scenario, params)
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
    return 0


if __name__ == "__main__":
    sys.exit(main())
