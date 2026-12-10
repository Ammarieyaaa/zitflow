"""Page Import des données. Responsable : Membre 1.

Convention de st.session_state (lue par app/page_modele.py) :
- st.session_state["donnees"]    = {"zones.csv": DataFrame, ...}  (les 14 tables de DONNEES)
- st.session_state["parametres"] = dict de parametres.json

Les fonctions de validation et de lecture sont pures (sans Streamlit) . L'interface est dans afficher_page(), appelée seulement quand Streamlit
exécute ce fichier comme page.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import html as _html  # noqa: E402
import io  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import re  # noqa: E402

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from app.page_modele import (  # noqa: E402
    a_savoir, afficher_tableau, encart, entete_page, fiche, lire_donnee_session,
    lire_parametres_session, panneau, pied_page, section, telecharger_csv,
)
from common.contract import (  # noqa: E402
    COLONNES_TEXTE, CONTRACT, DONNEES, IDENTIFIANTS, ContractError, check_columns,
)
from common.io import load_params, read_data  # noqa: E402

# --------------------------------------------------------------------------- #
# Constantes
# --------------------------------------------------------------------------- #
PARAMETRES = "parametres.json"
FICHIERS_CIBLES: list[str] = list(DONNEES) + [PARAMETRES]
EXTENSIONS = ["csv", "xlsx", "xls", "json"]
COORDONNEES = {"lat": (-90.0, 90.0), "lon": (-180.0, 180.0)}
MAX_ERREURS_AFFICHEES = 8

DOMAINES: dict[str, str] = {
    "zones.csv": "Localisation et collecte (zones de production)",
    "recolte.csv": "Collecte (récolte hebdomadaire)",
    "sites_candidats.csv": "Localisation (sites candidats)",
    "qualites.csv": "Mélange (qualités d'huile)",
    "produits.csv": "Mélange (produits finis)",
    "formats.csv": "Conditionnement (formats)",
    "lignes_conditionnement.csv": "Conditionnement (lignes)",
    "marches.csv": "Marchés (demande et contrats)",
    "prix_marches.csv": "Marchés (prix conditionnés)",
    "ports.csv": "Ports export (ports)",
    "fret.csv": "Ports export (fret)",
    "noeuds.csv": "Réseau routier (nœuds)",
    "arcs_routiers.csv": "Tournées (arcs routiers)",
    "clients.csv": "Tournées (clients)",
    PARAMETRES: "Paramètres globaux",
}


# --------------------------------------------------------------------------- #
# Validation (fonctions pures)
# --------------------------------------------------------------------------- #
def _apercu(valeurs, n: int = 5) -> str:
    """Quelques valeurs distinctes, pour les messages d'erreur."""
    uniques = list(dict.fromkeys(str(v) for v in valeurs))
    return ", ".join(uniques[:n]) + (" …" if len(uniques) > n else "")


def _resume_ids(autorises) -> str:
    """Résumé lisible d'un ensemble d'identifiants : Z01–Z12, EV, V, VC..."""
    groupes: dict[str, list[str]] = {}
    for v in sorted(map(str, autorises)):
        groupes.setdefault(re.match(r"[A-Za-z]*", v).group(), []).append(v)
    return ", ".join(g[0] if len(g) == 1 else f"{g[0]}–{g[-1]}" for g in groupes.values())


def _valeurs_autorisees(nom_fichier: str, colonne: str):
    """Valeurs autorisées d'une colonne, ou None si la colonne n'est pas un identifiant."""
    if nom_fichier == "arcs_routiers.csv" and colonne in ("de", "vers"):
        return IDENTIFIANTS["id_noeud"] | IDENTIFIANTS["id_site"] | IDENTIFIANTS["id_client"]
    return IDENTIFIANTS.get(colonne)


def _est_autorise(valeur, autorises) -> bool:
    try:
        return valeur in autorises
    except TypeError:  # valeur non hachable (liste JSON...)
        return False


def valider_table_entree(df: pd.DataFrame, nom_fichier: str) -> list[str]:
    """Liste des erreurs d'une table d'entrée (vide si le fichier est valide).

    1. colonnes exactes et dans l'ordre (common.contract.check_columns) ;
    2. tableau non vide et sans case vide ;
    3. identifiants connus (IDENTIFIANTS ; de/vers de arcs_routiers.csv : nœud, site ou client) ;
    4. colonnes numériques (hors COLONNES_TEXTE) : nombres >= 0 (lat et lon : coordonnées valides).
    """
    try:
        check_columns(df, nom_fichier)
    except ContractError as erreur:
        return [str(erreur)]
    if df.empty:
        return [f"{nom_fichier} : le fichier est vide (aucune ligne de données)."]

    erreurs: list[str] = []

    vides = df.isna().sum()
    vides = vides[vides > 0]
    if len(vides):
        detail = ", ".join(f"{col} : {int(n)}" for col, n in vides.items())
        erreurs.append(f"{nom_fichier} : {int(vides.sum())} case(s) vide(s) ({detail}).")

    for col in df.columns:
        autorises = _valeurs_autorisees(nom_fichier, col)
        if autorises is None:
            continue
        inconnus = [v for v in df[col].dropna() if not _est_autorise(v, autorises)]
        if inconnus:
            erreurs.append(f"{nom_fichier} : colonne « {col} », identifiant(s) inconnu(s) : "
                           f"{_apercu(inconnus)} (autorisés : {_resume_ids(autorises)}).")

    for col in df.columns:
        if col in COLONNES_TEXTE:
            continue
        serie = df[col].dropna()
        try:
            nombres = pd.to_numeric(serie, errors="coerce")
        except (TypeError, ValueError):
            nombres = pd.Series(np.nan, index=serie.index)
        illisibles = serie[nombres.isna()]
        if len(illisibles):
            erreurs.append(f"{nom_fichier} : colonne « {col} », valeur(s) non numérique(s) : "
                           f"{_apercu(illisibles)}.")
            continue
        nombres = nombres.astype(float)
        if not np.isfinite(nombres).all():
            erreurs.append(f"{nom_fichier} : colonne « {col} », valeur(s) infinie(s) interdite(s).")
        elif col in COORDONNEES:
            bas, haut = COORDONNEES[col]
            hors = nombres[(nombres < bas) | (nombres > haut)]
            if len(hors):
                erreurs.append(f"{nom_fichier} : colonne « {col} », coordonnée(s) hors de [{bas:g} ; {haut:g}] : "
                               f"{_apercu(hors)}.")
        elif (nombres < 0).any():
            erreurs.append(f"{nom_fichier} : colonne « {col} », valeur(s) négative(s) interdite(s) : "
                           f"{_apercu(nombres[nombres < 0])}.")
    return erreurs


def _est_nombre(valeur) -> bool:
    return isinstance(valeur, (int, float)) and not isinstance(valeur, bool) and math.isfinite(valeur)


def _verifier_valeur(chemin: str, valeur, ref, erreurs: list[str]) -> None:
    """Compare une valeur importée à la valeur de référence (type, finitude, structure)."""
    if ref is None:
        return
    if isinstance(ref, bool):
        if not isinstance(valeur, bool):
            erreurs.append(f"{PARAMETRES} : « {chemin} » doit être vrai ou faux, reçu {valeur!r}.")
    elif isinstance(ref, (int, float)):
        if not _est_nombre(valeur):
            erreurs.append(f"{PARAMETRES} : « {chemin} » doit être un nombre fini, reçu {valeur!r}.")
    elif isinstance(ref, str):
        if not isinstance(valeur, str):
            erreurs.append(f"{PARAMETRES} : « {chemin} » doit être un texte, reçu {valeur!r}.")
    elif isinstance(ref, list):
        if not isinstance(valeur, list):
            erreurs.append(f"{PARAMETRES} : « {chemin} » doit être une liste, reçu {valeur!r}.")
        elif ref and all(_est_nombre(x) for x in ref):
            if len(valeur) != len(ref):
                erreurs.append(f"{PARAMETRES} : « {chemin} » doit contenir {len(ref)} valeur(s), "
                               f"reçu {len(valeur)}.")
            elif not all(_est_nombre(x) for x in valeur):
                erreurs.append(f"{PARAMETRES} : « {chemin} » doit contenir uniquement des nombres finis.")
    elif isinstance(ref, dict):
        if not isinstance(valeur, dict):
            erreurs.append(f"{PARAMETRES} : « {chemin} » doit être un objet, reçu {valeur!r}.")
            return
        for cle, sous_ref in ref.items():
            if cle not in valeur:
                erreurs.append(f"{PARAMETRES} : clé manquante « {chemin}.{cle} ».")
            else:
                _verifier_valeur(f"{chemin}.{cle}", valeur[cle], sous_ref, erreurs)


def valider_parametres(params: dict, reference: dict) -> list[str]:
    """Liste des erreurs de parametres.json (vide si valide).

    `reference` = load_params() : toutes ses clés doivent exister dans `params`, avec des valeurs
    de même nature (nombres finis, listes de nombres de même longueur, textes...).
    """
    if not isinstance(params, dict):
        return [f"{PARAMETRES} : le contenu doit être un objet JSON (clés et valeurs)."]
    if not params:
        return [f"{PARAMETRES} : le fichier est vide."]
    erreurs: list[str] = []
    manquantes = [cle for cle in reference if cle not in params]
    if manquantes:
        erreurs.append(f"{PARAMETRES} : clé(s) manquante(s) : {', '.join(manquantes)}.")
    for cle, ref in reference.items():
        if cle in params:
            _verifier_valeur(cle, params[cle], ref, erreurs)
    return erreurs


# --------------------------------------------------------------------------- #
# Reconnaissance du nom de fichier et lecture (fonctions pures)
# --------------------------------------------------------------------------- #
def detecter_fichier_cible(nom_fichier: str) -> str | None:
    """Fichier C3 visé d'après le nom déposé, ou None.

    Insensible à la casse, à l'extension (csv, xlsx, xls, json) et aux suffixes :
    « Zones_v2.XLSX » ou « zones (1).csv » donnent zones.csv. Les fichiers de sortie du contrat
    (produits_finis.csv...) ne sont pas des entrées : ils ne sont pas reconnus.
    """
    stem = re.sub(r"\s+", "_", Path(nom_fichier).stem.strip().lower())
    candidats: dict[str, str | None] = {Path(c).stem: None for c in CONTRACT}
    candidats.update({Path(c).stem: c for c in FICHIERS_CIBLES})
    if stem in candidats:
        return candidats[stem]
    for candidat in sorted(candidats, key=len, reverse=True):
        if re.match(rf"{re.escape(candidat)}(?![a-z0-9])", stem):
            return candidats[candidat]
    return None


def _decoder(contenu: bytes) -> str:
    try:
        return contenu.decode("utf-8-sig")
    except UnicodeDecodeError:
        return contenu.decode("latin-1")


def _lire_json(contenu: bytes):
    try:
        return json.loads(_decoder(contenu))
    except json.JSONDecodeError as erreur:
        raise ValueError(f"JSON invalide (ligne {erreur.lineno}, colonne {erreur.colno}) : {erreur.msg}.") from erreur


def _lire_csv(contenu: bytes) -> pd.DataFrame:
    texte = _decoder(contenu)
    if not texte.strip():
        raise ValueError("le fichier est vide.")
    entete = texte.lstrip().splitlines()[0]
    sep = ";" if entete.count(";") > entete.count(",") else ","
    try:
        return pd.read_csv(io.StringIO(texte), sep=sep)
    except (pd.errors.ParserError, pd.errors.EmptyDataError) as erreur:
        raise ValueError(f"CSV illisible : {erreur}") from erreur


def _lire_excel(contenu: bytes) -> pd.DataFrame:
    try:
        return pd.read_excel(io.BytesIO(contenu))
    except Exception as erreur:  # openpyxl / xlrd lèvent des erreurs variées
        raise ValueError(f"fichier Excel illisible ({type(erreur).__name__}) : {erreur}") from erreur


def _table_depuis_json(objet) -> pd.DataFrame:
    """Liste d'enregistrements, ou dictionnaire {colonne: valeurs}, ou {"nom": liste d'enregistrements}."""
    try:
        if isinstance(objet, list):
            return pd.DataFrame(objet)
        if isinstance(objet, dict) and objet:
            if all(isinstance(v, list) for v in objet.values()):
                unique = next(iter(objet.values()))
                if len(objet) == 1 and unique and all(isinstance(x, dict) for x in unique):
                    return pd.DataFrame(unique)
                return pd.DataFrame(objet)
    except ValueError as erreur:
        raise ValueError(f"structure JSON inutilisable : {erreur}") from erreur
    raise ValueError("un JSON de table doit être une liste d'enregistrements ou un dictionnaire {colonne: valeurs}.")


def lire_fichier_importe(nom_fichier: str, contenu: bytes, cible: str):
    """Lit un fichier déposé : DataFrame pour une table, dict pour parametres.json.

    Lève ValueError avec un message clair si le fichier est illisible.
    """
    extension = Path(nom_fichier).suffix.lower().lstrip(".")
    if extension not in EXTENSIONS:
        raise ValueError(f"extension « .{extension} » non acceptée (csv, xlsx, xls ou json).")
    if cible == PARAMETRES:
        if extension != "json":
            raise ValueError("parametres.json doit être fourni en JSON (objet clés et valeurs).")
        return _lire_json(contenu)
    if extension == "csv":
        df = _lire_csv(contenu)
    elif extension in ("xlsx", "xls"):
        df = _lire_excel(contenu)
    else:
        df = _table_depuis_json(_lire_json(contenu))
    df.columns = [str(c).strip() for c in df.columns]
    return df


def _reference_parametres() -> dict:
    try:
        return load_params()
    except Exception:
        return {}


def analyser_import(nom_fichier: str, contenu: bytes, cible: str | None = None):
    """Détecte, lit et valide un fichier. Renvoie (cible, objet, erreurs).

    `objet` (DataFrame ou dict) vaut None dès qu'il y a une erreur : rien ne doit alors être enregistré.
    """
    if cible is None:
        cible = detecter_fichier_cible(nom_fichier)
        if cible is None:
            return None, None, ["nom de fichier non reconnu : renommez-le d'après l'un des 15 fichiers attendus "
                                "(ex. zones.csv, parametres.json) ou utilisez l'import fichier par fichier."]
    try:
        objet = lire_fichier_importe(nom_fichier, contenu, cible)
    except ValueError as erreur:
        return cible, None, [f"{cible} : {erreur}"]
    erreurs = (valider_parametres(objet, _reference_parametres()) if cible == PARAMETRES
               else valider_table_entree(objet, cible))
    return cible, (None if erreurs else objet), erreurs


# --------------------------------------------------------------------------- #
# État de session
# --------------------------------------------------------------------------- #
def _generation() -> int:
    """Change à chaque réinitialisation : vide les zones de dépôt (clés des file_uploader)."""
    return int(st.session_state.get("import_gen", 0))


def est_importe(nom: str) -> bool:
    if nom == PARAMETRES:
        return isinstance(st.session_state.get("parametres"), dict)
    return nom in (st.session_state.get("donnees") or {})


def donnee_active(nom: str):
    """Données actives (session sinon data/), ou None si indisponibles."""
    try:
        return lire_parametres_session() if nom == PARAMETRES else lire_donnee_session(nom)
    except Exception:
        return None


def _volume(objet) -> str:
    if objet is None:
        return "indisponible"
    if isinstance(objet, dict):
        return f"{len(objet)} paramètre(s)"
    return f"{len(objet)} ligne(s)"


def _source(nom: str) -> str:
    return "Fichier importé" if est_importe(nom) else "Jeu de référence"


def tableau_recapitulatif() -> pd.DataFrame:
    return pd.DataFrame([
        {"Fichier": nom, "Domaine métier": DOMAINES[nom], "Source active": _source(nom),
         "Volume": _volume(donnee_active(nom))}
        for nom in FICHIERS_CIBLES
    ])


def reinitialiser_imports() -> None:
    for cle in ("donnees", "parametres", "import_resultats"):
        st.session_state.pop(cle, None)
    st.session_state["import_gen"] = _generation() + 1


def _importer(nom_fichier: str, contenu: bytes, cible: str | None) -> tuple[str, list[str]]:
    """Analyse un fichier et, s'il est valide, l'enregistre en session. Renvoie (ton, messages)."""
    cible, objet, erreurs = analyser_import(nom_fichier, contenu, cible)
    if erreurs:
        messages = [f"« {nom_fichier} » refusé ({len(erreurs)} problème(s)) : "
                    "les données déjà en session sont conservées."]
        messages += erreurs[:MAX_ERREURS_AFFICHEES]
        if len(erreurs) > MAX_ERREURS_AFFICHEES:
            messages.append(f"… et {len(erreurs) - MAX_ERREURS_AFFICHEES} autre(s) problème(s).")
        return "erreur", messages
    if cible == PARAMETRES:
        st.session_state["parametres"] = objet
    else:
        donnees = st.session_state.get("donnees")
        if not isinstance(donnees, dict):
            donnees = {}
            st.session_state["donnees"] = donnees
        donnees[cible] = objet
    return "succes", [f"« {nom_fichier} » importé comme {cible} : {_volume(objet)}. "
                      "Les modules utiliseront ces données."]


def _traiter_depots(fichiers, cible_forcee: str | None) -> None:
    """Traite chaque fichier déposé une seule fois, puis affiche son retour."""
    resultats = st.session_state.setdefault("import_resultats", {})
    cles = []
    nouveau = False
    for f in fichiers or []:
        cle = f"{cible_forcee or 'lot'}|{getattr(f, 'file_id', None) or f'{f.name}:{f.size}'}"
        cles.append(cle)
        if cle not in resultats:
            resultats[cle] = _importer(f.name, f.getvalue(), cible_forcee)
            nouveau = True
    if nouveau:
        st.rerun()  # rafraîchit la vue d'ensemble, affichée plus haut dans la page
    for cle in cles:
        ton, messages = resultats[cle]
        for message in messages:
            encart(message, ton)


# --------------------------------------------------------------------------- #
# Interface
# --------------------------------------------------------------------------- #
def _onglet_lot() -> None:
    with panneau("Dépôt de plusieurs fichiers", cle="import-lot"):
        fichiers = st.file_uploader(
            "Déposez un ou plusieurs fichiers (CSV, Excel ou JSON)", type=EXTENSIONS,
            accept_multiple_files=True, key=f"import_lot_{_generation()}")
    a_savoir("Le fichier visé est reconnu d'après son nom, sans tenir compte de la casse, de l'extension "
             "ni des suffixes : Zones_v2.xlsx devient zones.csv. Un fichier refusé ne modifie rien.")
    _traiter_depots(fichiers, None)


def _onglet_c3() -> None:
    cible = st.selectbox("Fichier à importer", FICHIERS_CIBLES, key="import_cible")
    actif = donnee_active(cible)
    fiche([
        ("Domaine métier", _html.escape(DOMAINES[cible])),
        ("Source active", _html.escape(_source(cible))),
        ("Volume", _html.escape(_volume(actif))),
    ])

    if cible == PARAMETRES:
        reference = _reference_parametres()
        cles = ", ".join(reference) if reference else "référence indisponible"
        encart(f"Clés attendues : {cles}.", "info")
        if reference:
            st.download_button(
                "Télécharger le fichier de référence actuel",
                json.dumps(reference, ensure_ascii=False, indent=2).encode("utf-8"),
                file_name=PARAMETRES, mime="application/json", key="zp-dl-import-parametres")
    else:
        encart("Colonnes attendues, dans cet ordre : " + ", ".join(DONNEES[cible]) + ".", "info")
        try:
            telecharger_csv(read_data(cible), cible, cle=f"import-{Path(cible).stem}",
                            libelle="Télécharger le fichier de référence actuel")
        except FileNotFoundError:
            encart(f"Le fichier de référence {cible} est introuvable.", "attention")

    with panneau(f"Importer {cible}", cle="import-c3"):
        fichiers = st.file_uploader(
            f"Fichier {cible} (CSV, Excel ou JSON)", type=EXTENSIONS, accept_multiple_files=True,
            key=f"import_un_{Path(cible).stem}_{_generation()}")
    _traiter_depots(fichiers, cible)

    section("Aperçu des données actives")
    if actif is None:
        encart("Aucune donnée active : importez un fichier pour alimenter ce tableau.", "attention")
    elif isinstance(actif, dict):
        afficher_tableau(pd.DataFrame({"Paramètre": list(actif),
                                       "Valeur": [json.dumps(v, ensure_ascii=False) for v in actif.values()]}),
                         hauteur=220)
    else:
        afficher_tableau(actif, hauteur=220)


def afficher_page() -> None:
    entete_page(
        "Import des données", membre=1, module=None,
        description="Chargez et validez vos fichiers d'entrée (CSV, Excel ou JSON) pour alimenter "
                    "les 9 modules de ZitFlow.",
    )

    section("Vue d'ensemble", "Les 15 entrées de ZitFlow et la source utilisée par les modules.")
    nb_importes = sum(est_importe(nom) for nom in FICHIERS_CIBLES)
    fiche([
        ("Fichiers importés", f"{nb_importes} / {len(FICHIERS_CIBLES)}"),
        ("Jeu de référence actif", f"{len(FICHIERS_CIBLES) - nb_importes} / {len(FICHIERS_CIBLES)}"),
    ])
    afficher_tableau(tableau_recapitulatif(), hauteur=560)
    if st.button("Réinitialiser toutes les données importées", key="zp-dl-import-reset",
                 disabled=nb_importes == 0):
        reinitialiser_imports()
        st.session_state["zp_message"] = (
            "succes", "Données importées effacées : les modules utilisent de nouveau le jeu de référence par défaut.")
        st.rerun()

    section("Importer des fichiers", "Un fichier invalide est refusé en entier et ne remplace rien.")
    onglet_lot, onglet_c3 = st.tabs(["Import par lot (multi-fichiers)", "Import fichier par fichier"])
    with onglet_lot:
        _onglet_lot()
    with onglet_c3:
        _onglet_c3()
    pied_page()


if __name__ == "__main__":
    afficher_page()