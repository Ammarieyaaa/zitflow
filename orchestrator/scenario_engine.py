"""Moteur de scénarios de ZitFlow (tâche commune du Membre 5 – May).

Permet de :
1. Charger et valider les scénarios S0 à S8 depuis orchestrator/scenarios.json.
2. Copier les données de référence dans un espace indépendant sans jamais toucher à data/.
3. Appliquer les perturbations déclarées (CSV et JSON) et vérifier leur bonne application.
4. Exécuter la chaîne M1 -> M9 via l'orchestrateur existant (orchestrator/run_all.py).
5. Extraire les KPI réels depuis les metrics.json et sorties CSV, et calculer les écarts vs S0.
"""
from __future__ import annotations

import json
import shutil
import sys
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import pandas as pd

from common.contract import MODULES
from common.io import DATA_DIR, OUTPUTS_DIR, load_params

RACINE = Path(__file__).resolve().parent.parent
SCENARIOS_PATH = Path(__file__).resolve().parent / "scenarios.json"
SCENARIOS_DATA_DIR = OUTPUTS_DIR / "_scenarios_data"

# Liste des modules dont la somme des objectifs représente le coût total de la chaîne (selon Membre 4)
MODULES_COUT = ["M1", "M2", "M3", "M4", "M6", "M8", "M9"]
ORDRE_MODULES = [f"M{i}" for i in range(1, 10)]

CHAMPS_SCENARIO_OBLIGATOIRES = (
    "id",
    "nom",
    "description",
    "modules_impactes",
    "fichier_concerne",
    "parametres_modifies",
    "modifications",
    "effets_attendus",
)

DEFINITIONS_KPIS: list[tuple[str, str, str]] = [
    ("cout_total_dt", "Coût total de la chaîne", "DT"),
    ("recette_totale_dt", "Recette totale", "DT"),
    ("marge_dt", "Marge nette", "DT"),
    ("olives_perdues_t", "Olives perdues", "t"),
    ("olives_perdues_pct", "Part d'olives perdues", "%"),
    ("utilisation_huileries_pct", "Utilisation des huileries", "%"),
    ("part_ev_pct", "Part d'extra vierge (EV)", "%"),
    ("contrats_honores_pct", "Contrats honorés", "%"),
    ("manque_contrats_t", "Manque sur contrats", "t"),
    ("km_parcourus", "Distance parcourue (tournées)", "km"),
]


class ScenarioError(ValueError):
    """Erreur claire liée à la configuration, l'application ou l'exécution d'un scénario."""


# ---------------------------------------------------------------------------
# 1. Chargement et validation de scenarios.json
# ---------------------------------------------------------------------------
def valider_scenario(scenario: dict[str, Any]) -> None:
    """Vérifie qu'une définition de scénario contient tous les champs attendus."""
    if not isinstance(scenario, dict):
        raise ScenarioError("Une entrée de scénario doit être un objet JSON.")
    manquants = [c for c in CHAMPS_SCENARIO_OBLIGATOIRES if c not in scenario]
    if manquants:
        ident = scenario.get("id", "<inconnu>")
        raise ScenarioError(f"Scénario « {ident} » incomplet, champ(s) manquant(s) : {', '.join(manquants)}")
    if not isinstance(scenario["modifications"], list):
        raise ScenarioError(f"Scénario « {scenario['id']} » : 'modifications' doit être une liste.")
    for idx, mod in enumerate(scenario["modifications"], start=1):
        for cle in ("fichier", "parametre", "operation", "valeur"):
            if cle not in mod:
                raise ScenarioError(
                    f"Scénario « {scenario['id']} », modification #{idx} : clé « {cle} » manquante."
                )
        if mod["operation"] not in ("set", "multiply"):
            raise ScenarioError(
                f"Scénario « {scenario['id']} », modification #{idx} : "
                f"opération « {mod['operation']} » invalide (attendu : 'set' ou 'multiply')."
            )


def charger_scenarios(chemin: str | Path | None = None) -> list[dict[str, Any]]:
    """Charge et valide la liste des scénarios depuis orchestrator/scenarios.json."""
    fichier = Path(chemin) if chemin is not None else SCENARIOS_PATH
    if not fichier.is_file():
        raise ScenarioError(f"Fichier de configuration des scénarios introuvable : {fichier}")
    try:
        contenu = json.loads(fichier.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ScenarioError(f"Fichier JSON des scénarios invalide ({fichier.name}) : {exc}") from exc

    if not isinstance(contenu, dict) or not isinstance(contenu.get("scenarios"), list):
        raise ScenarioError(f"{fichier.name} doit contenir un objet JSON avec la clé liste 'scenarios'.")

    scenarios = contenu["scenarios"]
    vus: set[str] = set()
    for sc in scenarios:
        valider_scenario(sc)
        sid = str(sc["id"])
        if sid in vus:
            raise ScenarioError(f"Identifiant de scénario dupliqué dans {fichier.name} : « {sid} ».")
        vus.add(sid)
    return scenarios


def obtenir_scenario(scenario_id: str, chemin: str | Path | None = None) -> dict[str, Any]:
    """Renvoie la définition d'un scénario par son id (accepte aussi 'reference' comme alias de S0)."""
    scenarios = charger_scenarios(chemin)
    cible = "S0" if scenario_id == "reference" else scenario_id
    for sc in scenarios:
        if sc["id"] == cible or sc.get("dossier") == scenario_id:
            return sc
    disponibles = ", ".join(sc["id"] for sc in scenarios)
    raise ScenarioError(f"Scénario « {scenario_id} » inconnu. Scénarios disponibles : {disponibles}.")


def dossier_sortie_scenario(scenario_id: str, chemin: str | Path | None = None) -> str:
    """Nom du sous-dossier dans outputs/ pour un scénario donné (ex. S0 -> reference, S1 -> S1)."""
    sc = obtenir_scenario(scenario_id, chemin=chemin)
    return str(sc.get("dossier") or sc["id"])


# ---------------------------------------------------------------------------
# 2. Copie isolée et application des perturbations
# ---------------------------------------------------------------------------
def copier_donnees_reference(data_dir: str | Path, dest_dir: str | Path) -> Path:
    """Copie proprement les données de référence (.csv, .json, utils.py) vers dest_dir."""
    source = Path(data_dir)
    cible = Path(dest_dir)
    if not source.is_dir():
        raise ScenarioError(f"Dossier de données de référence introuvable : {source}")

    if cible.exists():
        shutil.rmtree(cible)
    cible.mkdir(parents=True, exist_ok=True)

    fichiers_copies = 0
    for item in source.iterdir():
        if item.is_file() and item.suffix.lower() in (".csv", ".json", ".py"):
            shutil.copy2(item, cible / item.name)
            fichiers_copies += 1

    if fichiers_copies == 0:
        raise ScenarioError(f"Aucun fichier de données (.csv/.json) trouvé dans {source}")
    return cible


def _appliquer_modif_json(chemin: Path, mod: dict[str, Any]) -> dict[str, Any]:
    """Applique et vérifie une modification sur un fichier JSON (ex. parametres.json)."""
    try:
        donnees = json.loads(chemin.read_text(encoding="utf-8"))
    except Exception as exc:
        raise ScenarioError(f"Impossible de lire {chemin.name} : {exc}") from exc

    param = str(mod["parametre"])
    op = mod["operation"]
    valeur = mod["valeur"]

    if op == "multiply":
        if param not in donnees:
            raise ScenarioError(f"Paramètre « {param} » introuvable dans {chemin.name}.")
        avant = float(donnees[param])
        attendu: Any = round(avant * float(valeur), 9)
        donnees[param] = attendu
    else:  # "set"
        # Pour les paramètres existants, on vérifie leur présence (seule la surcharge sites_interdits peut être ajoutée)
        if param not in donnees and param != "sites_interdits":
            raise ScenarioError(f"Paramètre « {param} » introuvable dans {chemin.name}.")
        avant = donnees.get(param)
        attendu = valeur
        donnees[param] = attendu

    chemin.write_text(json.dumps(donnees, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # Contrôle post-écriture
    relit = json.loads(chemin.read_text(encoding="utf-8"))
    if isinstance(attendu, (int, float)) and not isinstance(attendu, bool):
        if abs(float(relit.get(param)) - float(attendu)) > 1e-6:
            raise ScenarioError(f"Vérification échouée pour {chemin.name}:{param}.")
    elif relit.get(param) != attendu:
        raise ScenarioError(f"Vérification échouée pour {chemin.name}:{param}.")

    return {"fichier": chemin.name, "parametre": param, "avant": avant, "apres": relit[param]}


def _appliquer_modif_csv(chemin: Path, mod: dict[str, Any]) -> dict[str, Any]:
    """Applique et vérifie une modification sur une colonne d'un fichier CSV."""
    try:
        df = pd.read_csv(chemin, encoding="utf-8")
    except Exception as exc:
        raise ScenarioError(f"Impossible de lire {chemin.name} : {exc}") from exc

    param = str(mod["parametre"])
    if param not in df.columns:
        raise ScenarioError(f"Colonne « {param} » introuvable dans {chemin.name}.")

    filtre = mod.get("filtre")
    if filtre:
        col_filtre = str(filtre["colonne"])
        vals_filtre = list(filtre["valeurs"])
        if col_filtre not in df.columns:
            raise ScenarioError(f"Colonne de filtre « {col_filtre} » introuvable dans {chemin.name}.")
        masque = df[col_filtre].isin(vals_filtre)
        if not masque.any():
            raise ScenarioError(
                f"Aucune ligne trouvée dans {chemin.name} pour {col_filtre} ∈ {vals_filtre}."
            )
    else:
        masque = pd.Series(True, index=df.index)

    df[param] = pd.to_numeric(df[param], errors="raise").astype(float)
    avant_vals = df.loc[masque, param]
    op = mod["operation"]
    val = float(mod["valeur"])

    if op == "multiply":
        attendus = (avant_vals * val).round(6)
    else:  # "set"
        attendus = pd.Series(round(val, 6), index=avant_vals.index)

    df.loc[masque, param] = attendus
    df.to_csv(chemin, index=False, encoding="utf-8", lineterminator="\n")

    # Contrôle post-écriture sur disque
    relit = pd.read_csv(chemin, encoding="utf-8")
    apres_vals = pd.to_numeric(relit.loc[masque, param], errors="raise").astype(float)
    if (apres_vals - attendus).abs().max() > 1e-5:
        raise ScenarioError(f"Vérification échouée après écriture de {chemin.name}:{param}.")

    return {
        "fichier": chemin.name,
        "parametre": param,
        "nb_lignes_modifiees": int(masque.sum()),
        "moyenne_avant": round(float(avant_vals.mean()), 4),
        "moyenne_apres": round(float(apres_vals.mean()), 4),
    }


def appliquer_modifications(dest_data_dir: Path, scenario: dict[str, Any]) -> list[dict[str, Any]]:
    """Applique toutes les modifications d'un scénario dans le dossier isolé dest_data_dir."""
    verifications: list[dict[str, Any]] = []
    for mod in scenario["modifications"]:
        chemin = dest_data_dir / str(mod["fichier"])
        if not chemin.is_file():
            raise ScenarioError(
                f"Fichier cible « {mod['fichier']} » introuvable dans {dest_data_dir} "
                f"(scénario {scenario['id']})."
            )
        if chemin.suffix.lower() == ".json":
            verifications.append(_appliquer_modif_json(chemin, mod))
        elif chemin.suffix.lower() == ".csv":
            verifications.append(_appliquer_modif_csv(chemin, mod))
        else:
            raise ScenarioError(f"Type de fichier non supporté pour modification : {chemin.name}")
    return verifications


def appliquer_scenario(
    scenario_id: str,
    data_dir: str | Path | None = None,
    output_dir: str | Path | None = None,
    scenarios_path: str | Path | None = None,
) -> dict[str, Any]:
    """Prépare un environnement de données indépendant et un dossier de sortie pour scenario_id.

    Ne modifie jamais les fichiers originaux de data/.
    Renvoie un dictionnaire contenant :
      - scenario_id, dossier, scenario
      - data_dir (Path des données copiées et modifiées)
      - output_dir (Path du dossier de sortie du scénario)
      - params (dict chargé depuis parametres.json modifié)
      - verifications (liste des contrôles effectués)
    """
    sc = obtenir_scenario(scenario_id, chemin=scenarios_path)
    dossier = str(sc.get("dossier") or sc["id"])
    ref_data_dir = Path(data_dir) if data_dir is not None else DATA_DIR

    if output_dir is not None:
        out_root = Path(output_dir)
        work_data_dir = out_root / "_data"
    else:
        out_root = OUTPUTS_DIR / dossier
        work_data_dir = SCENARIOS_DATA_DIR / dossier

    copier_donnees_reference(ref_data_dir, work_data_dir)
    verifications = appliquer_modifications(work_data_dir, sc)
    out_root.mkdir(parents=True, exist_ok=True)

    params_path = work_data_dir / "parametres.json"
    if not params_path.is_file():
        raise ScenarioError(f"parametres.json introuvable dans {work_data_dir}.")
    params = load_params(params_path)

    return {
        "scenario_id": sc["id"],
        "dossier": dossier,
        "scenario": sc,
        "data_dir": work_data_dir,
        "output_dir": out_root,
        "params": params,
        "verifications": verifications,
    }


# ---------------------------------------------------------------------------
# 3. Exécution via l'orchestrateur existant (Membre 7)
# ---------------------------------------------------------------------------
@contextmanager
def _avec_dossier_donnees(data_dir: Path):
    """Redirige temporairement common.io.DATA_DIR (et les caches associés) vers data_dir."""
    import common.io as cio

    ancien_data_dir = cio.DATA_DIR
    m5_mod = sys.modules.get("modules.m5_melange.optimizer")
    ancien_m5_dir = getattr(m5_mod, "DATA_DIR", None) if m5_mod else None

    cio.DATA_DIR = Path(data_dir)
    cio._tables_prix.cache_clear()
    if m5_mod is not None and hasattr(m5_mod, "DATA_DIR"):
        m5_mod.DATA_DIR = Path(data_dir)
    try:
        yield
    finally:
        cio.DATA_DIR = ancien_data_dir
        cio._tables_prix.cache_clear()
        m5_mod_apres = sys.modules.get("modules.m5_melange.optimizer")
        if m5_mod_apres is not None and hasattr(m5_mod_apres, "DATA_DIR"):
            m5_mod_apres.DATA_DIR = ancien_m5_dir if ancien_m5_dir is not None else ancien_data_dir


def executer_scenario(
    scenario_id: str,
    data_dir: str | Path | None = None,
    scenarios_path: str | Path | None = None,
) -> dict[str, Any]:
    """Prépare les données du scénario, appelle orchestrator.run_all.run_chain() et retourne le bilan."""
    from orchestrator.run_all import run_chain

    prep = appliquer_scenario(scenario_id, data_dir=data_dir, scenarios_path=scenarios_path)
    dossier = prep["dossier"]

    with _avec_dossier_donnees(prep["data_dir"]):
        etats = run_chain(scenario=dossier, params=dict(prep["params"]))

    modules_infaisables = [e["module"] for e in etats if e.get("statut") == "infaisable"]
    modules_erreur = [e["module"] for e in etats if e.get("remarque")]
    modules_mock = [e["module"] for e in etats if e.get("statut") == "mock"]
    modules_reels = [e["module"] for e in etats if e.get("statut") in ("optimal", "faisable")]

    kpis = extraire_kpis(
        dossier,
        outputs_dir=OUTPUTS_DIR,
        data_dir=prep["data_dir"],
        scenarios_path=scenarios_path,
    )

    return {
        "scenario_id": prep["scenario_id"],
        "dossier": dossier,
        "scenario": prep["scenario"],
        "data_dir": prep["data_dir"],
        "output_dir": prep["output_dir"],
        "verifications": prep["verifications"],
        "etats": etats,
        "modules_reels": modules_reels,
        "modules_mock": modules_mock,
        "modules_infaisables": modules_infaisables,
        "modules_erreur": modules_erreur,
        "est_complet": len(modules_infaisables) == 0 and len(modules_erreur) == 0,
        "kpis": kpis,
    }


# ---------------------------------------------------------------------------
# 4. Lecture des metrics.json, calcul des KPI et comparaison à S0
# ---------------------------------------------------------------------------
def lire_metrics_scenario(
    scenario_id: str,
    outputs_dir: str | Path | None = None,
    scenarios_path: str | Path | None = None,
) -> dict[str, dict[str, Any] | None]:
    """Lit les metrics.json disponibles dans outputs/<dossier>/<module>/ pour chaque module M1..M9."""
    base = Path(outputs_dir) if outputs_dir is not None else OUTPUTS_DIR
    try:
        dossier = dossier_sortie_scenario(scenario_id, chemin=scenarios_path)
    except ScenarioError:
        dossier = scenario_id

    dossier_scenario = base / dossier
    resultats: dict[str, dict[str, Any] | None] = {}
    for code, nom_mod in MODULES.items():
        chemin = dossier_scenario / nom_mod / "metrics.json"
        if not chemin.is_file():
            resultats[code] = None
            continue
        try:
            resultats[code] = json.loads(chemin.read_text(encoding="utf-8"))
        except Exception:
            resultats[code] = {"module": code, "statut": "infaisable", "objectif": None, "indicateurs": {}}
    return resultats


def _lire_csv_si_existe(chemin: Path) -> pd.DataFrame | None:
    if not chemin.is_file():
        return None
    try:
        return pd.read_csv(chemin, encoding="utf-8")
    except Exception:
        return None


def _valeur_valide(m: dict[str, Any] | None) -> bool:
    return m is not None and m.get("statut") in ("optimal", "faisable", "mock")


def extraire_kpis(
    scenario_id: str,
    outputs_dir: str | Path | None = None,
    data_dir: str | Path | None = None,
    scenarios_path: str | Path | None = None,
) -> dict[str, Any]:
    """Calcule les KPI réels d'un scénario déjà exécuté (sans jamais inventer de zéros artificiels)."""
    base_out = Path(outputs_dir) if outputs_dir is not None else OUTPUTS_DIR
    try:
        dossier = dossier_sortie_scenario(scenario_id, chemin=scenarios_path)
    except ScenarioError:
        dossier = scenario_id

    dossier_out = base_out / dossier
    if data_dir is not None:
        dossier_data = Path(data_dir)
    elif (SCENARIOS_DATA_DIR / dossier / "parametres.json").is_file():
        dossier_data = SCENARIOS_DATA_DIR / dossier
    else:
        dossier_data = DATA_DIR

    metrics = lire_metrics_scenario(dossier, outputs_dir=base_out, scenarios_path=scenarios_path)
    existe = dossier_out.is_dir() and any(metrics[c] is not None for c in ORDRE_MODULES)

    statuts = {c: (metrics[c].get("statut") if metrics[c] else None) for c in ORDRE_MODULES}
    modules_manquants = [c for c in ORDRE_MODULES if metrics[c] is None]
    modules_infaisables = [c for c in ORDRE_MODULES if statuts[c] == "infaisable"]
    modules_mock = [c for c in ORDRE_MODULES if statuts[c] == "mock"]
    modules_reels = [c for c in ORDRE_MODULES if statuts[c] in ("optimal", "faisable")]

    # Paramètres de l'horizon pour les taux (utilisation, contrats)
    try:
        params = load_params(dossier_data / "parametres.json")
        nb_semaines = len(params.get("profil_recolte", [])) or 6
        jours_sem = float(params.get("jours_semaine", 7))
    except Exception:
        nb_semaines = 6
        jours_sem = 7.0

    # 1. Coût total : M1 + M2 + M3 + M4 + M6 + M8 + M9
    cout_total: float | None = None
    if all(_valeur_valide(metrics[c]) and metrics[c].get("objectif") is not None for c in MODULES_COUT):
        cout_total = round(sum(float(metrics[c]["objectif"]) for c in MODULES_COUT), 2)

    # 2. Recette totale : M7
    recette_totale: float | None = None
    m7 = metrics["M7"]
    if _valeur_valide(m7):
        ind7 = m7.get("indicateurs") or {}
        if ind7.get("recette_dt") is not None:
            recette_totale = round(float(ind7["recette_dt"]), 2)
        else:
            df_ventes = _lire_csv_si_existe(dossier_out / MODULES["M7"] / "ventes.csv")
            if df_ventes is not None and "recette_dt" in df_ventes.columns:
                recette_totale = round(float(df_ventes["recette_dt"].sum()), 2)

    # 3. Marge nette : recette - coût total
    marge: float | None = None
    if recette_totale is not None and cout_total is not None:
        marge = round(recette_totale - cout_total, 2)

    # 4. Olives perdues (t et %) : M2
    olives_perdues_t: float | None = None
    olives_perdues_pct: float | None = None
    m2 = metrics["M2"]
    if _valeur_valide(m2):
        ind2 = m2.get("indicateurs") or {}
        if ind2.get("olives_perdues_t") is not None:
            olives_perdues_t = float(ind2["olives_perdues_t"])
        else:
            df_pertes = _lire_csv_si_existe(dossier_out / MODULES["M2"] / "olives_perdues.csv")
            if df_pertes is not None and "olives_perdues_t" in df_pertes.columns:
                olives_perdues_t = round(float(df_pertes["olives_perdues_t"].sum()), 2)

        if ind2.get("olives_perdues_pct") is not None:
            olives_perdues_pct = float(ind2["olives_perdues_pct"])
        elif ind2.get("part_perdue_pct") is not None:
            olives_perdues_pct = float(ind2["part_perdue_pct"])

    # 5. Taux d'utilisation des huileries (%) : olives reçues / capacité saisonnière des huileries ouvertes
    utilisation_pct: float | None = None
    df_hui = _lire_csv_si_existe(dossier_out / MODULES["M1"] / "huileries_ouvertes.csv")
    df_col = _lire_csv_si_existe(dossier_out / MODULES["M2"] / "collecte.csv")
    if _valeur_valide(metrics["M1"]) and _valeur_valide(m2) and df_hui is not None and df_col is not None:
        if not df_hui.empty and "capacite_t_jour" in df_hui.columns and "olives_t" in df_col.columns:
            cap_tot = float(df_hui["capacite_t_jour"].sum()) * jours_sem * nb_semaines
            if cap_tot > 0:
                utilisation_pct = round(100.0 * float(df_col["olives_t"].sum()) / cap_tot, 2)

    # 6. Part d'extra vierge (EV, %) : M5
    part_ev_pct: float | None = None
    m5 = metrics["M5"]
    if _valeur_valide(m5):
        ind5 = m5.get("indicateurs") or {}
        if ind5.get("part_EV_pct") is not None:
            part_ev_pct = float(ind5["part_EV_pct"])
        else:
            df_finis = _lire_csv_si_existe(dossier_out / MODULES["M5"] / "produits_finis.csv")
            if df_finis is not None and not df_finis.empty:
                tot = float(df_finis["volume_t"].sum())
                if tot > 0:
                    ev = float(df_finis.loc[df_finis["id_produit"] == "EV", "volume_t"].sum())
                    part_ev_pct = round(100.0 * ev / tot, 2)

    # 7. Contrats honorés (%) et manque total (t) : M7
    contrats_honores_pct: float | None = None
    manque_contrats_t: float | None = None
    df_manques = _lire_csv_si_existe(dossier_out / MODULES["M7"] / "manques.csv")
    df_marches = _lire_csv_si_existe(dossier_data / "marches.csv")
    if _valeur_valide(m7) and df_manques is not None and "manque_t" in df_manques.columns:
        manque_contrats_t = round(float(df_manques["manque_t"].sum()), 2)
        if df_marches is not None and "contrat_min_t_sem" in df_marches.columns:
            total_contrat = float(df_marches["contrat_min_t_sem"].sum()) * nb_semaines
            if total_contrat > 0:
                honore = max(0.0, total_contrat - manque_contrats_t)
                contrats_honores_pct = round(100.0 * honore / total_contrat, 2)

    # 8. Kilomètres parcourus : M9
    km_parcourus: float | None = None
    m9 = metrics["M9"]
    if _valeur_valide(m9):
        ind9 = m9.get("indicateurs") or {}
        if ind9.get("km") is not None:
            km_parcourus = float(ind9["km"])
        else:
            df_tournees = _lire_csv_si_existe(dossier_out / MODULES["M9"] / "tournees.csv")
            if df_tournees is not None and "distance_km" in df_tournees.columns:
                km_parcourus = round(float(df_tournees["distance_km"].sum()), 2)

    return {
        "scenario": dossier,
        "existe": existe,
        "est_complet": len(modules_manquants) == 0 and len(modules_infaisables) == 0,
        "statuts": statuts,
        "modules_reels": modules_reels,
        "modules_mock": modules_mock,
        "modules_infaisables": modules_infaisables,
        "modules_manquants": modules_manquants,
        "valeurs": {
            "cout_total_dt": cout_total,
            "recette_totale_dt": recette_totale,
            "marge_dt": marge,
            "olives_perdues_t": olives_perdues_t,
            "olives_perdues_pct": olives_perdues_pct,
            "utilisation_huileries_pct": utilisation_pct,
            "part_ev_pct": part_ev_pct,
            "contrats_honores_pct": contrats_honores_pct,
            "manque_contrats_t": manque_contrats_t,
            "km_parcourus": km_parcourus,
        },
        "metrics": metrics,
    }


def calculer_comparaison(
    kpis_scenario: dict[str, Any],
    kpis_reference: dict[str, Any],
) -> pd.DataFrame:
    """Construit le tableau comparatif (KPI, S0, Scénario, Différence, Variation %) sans division par zéro."""
    vals_ref = kpis_reference.get("valeurs") or {}
    vals_sc = kpis_scenario.get("valeurs") or {}

    lignes = []
    for cle, libelle, unite in DEFINITIONS_KPIS:
        v_ref = vals_ref.get(cle)
        v_sc = vals_sc.get(cle)
        if v_ref is not None and v_sc is not None:
            diff = round(float(v_sc) - float(v_ref), 4)
            var_pct = round((diff / float(v_ref)) * 100.0, 2) if abs(float(v_ref)) > 1e-12 else None
        else:
            diff = None
            var_pct = None
        lignes.append(
            {
                "cle": cle,
                "KPI": f"{libelle} ({unite})",
                "unite": unite,
                "S0_reference": v_ref,
                "scenario": v_sc,
                "difference": diff,
                "variation_pct": var_pct,
            }
        )
    return pd.DataFrame(lignes)
