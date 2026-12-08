"""Contrat de données de ZitFlow (partie D du document).

FICHIER PARTAGÉ — GELÉ : plus aucun changement de colonnes.
Ne pas modifier sans ouvrir une issue et prévenir le groupe.

- CONTRACT  : {fichier de sortie: [colonnes exactes, dans l'ordre]}
- PRODUCER  : {fichier de sortie: module qui le produit}
- DONNEES   : {fichier de data/: [colonnes exactes]} (partie C3, colonnes validées par le groupe)
- MODULES   : {"M1": "m1_localisation", ...} (nom du dossier de chaque module)
- IDENTIFIANTS : valeurs autorisées pour chaque colonne d'identifiant (partie B2)
- CONVENTIONS : sens exact de certaines colonnes (décisions du groupe : M3, M4, M9)
"""
from __future__ import annotations

# --- Modules et dossiers (partie B3) ---------------------------------------
MODULES: dict[str, str] = {
    "M1": "m1_localisation",
    "M2": "m2_collecte",
    "M3": "m3_production",
    "M4": "m4_personnel",
    "M5": "m5_melange",
    "M6": "m6_conditionnement",
    "M7": "m7_marches",
    "M8": "m8_ports",
    "M9": "m9_tournees",
}

# --- Fichiers échangés entre modules (partie D) -----------------------------
CONTRACT: dict[str, list[str]] = {
    "huileries_ouvertes.csv": ["id_site", "ville", "lat", "lon", "capacite_t_jour", "nb_lignes", "cout_fixe_dt"],
    "affectation_zones.csv": ["id_zone", "id_site", "distance_km"],
    "collecte.csv": ["id_zone", "id_site", "semaine", "olives_t"],
    "olives_perdues.csv": ["id_zone", "semaine", "olives_perdues_t"],
    "production.csv": ["id_site", "semaine", "olives_fraiches_t", "olives_stockees_t", "lignes_lancees",
                       "huile_Q1_t", "huile_Q2_t", "huile_Q3_t"],
    "personnel.csv": ["id_site", "semaine", "postes_requis", "permanents", "saisonniers", "interimaires",
                      "postes_non_couverts", "lignes_max"],
    "melange.csv": ["id_site", "id_qualite", "id_produit", "semaine", "quantite_t"],
    "produits_finis.csv": ["id_produit", "semaine", "volume_t", "acidite_pct"],
    "conditionnement.csv": ["id_produit", "id_format", "semaine", "volume_t"],
    "lignes_format.csv": ["id_ligne", "semaine", "id_format"],
    "ventes.csv": ["id_produit", "id_format", "id_marche", "semaine", "volume_t", "recette_dt"],
    "manques.csv": ["id_marche", "semaine", "manque_t"],
    "routes_export.csv": ["id_marche", "semaine", "id_port", "chemin", "distance_km", "cout_dt"],
    "tournees.csv": ["semaine", "id_camion", "ordre", "de", "vers", "distance_km", "arrivee_min", "charge_t"],
}

PRODUCER: dict[str, str] = {
    "huileries_ouvertes.csv": "M1",
    "affectation_zones.csv": "M1",
    "collecte.csv": "M2",
    "olives_perdues.csv": "M2",
    "production.csv": "M3",
    "personnel.csv": "M4",
    "melange.csv": "M5",
    "produits_finis.csv": "M5",
    "conditionnement.csv": "M6",
    "lignes_format.csv": "M6",
    "ventes.csv": "M7",
    "manques.csv": "M7",
    "routes_export.csv": "M8",
    "tournees.csv": "M9",
}

# --- Conventions de sens des colonnes (décisions du groupe) -----------------
CONVENTIONS: dict[str, str] = {
    "production.csv/olives_stockees_t": (
        "olives MISES EN STOCK la semaine t (stock de fin de semaine, convention lot-sizing). "
        "Les olives stockées triturées la semaine t valent olives_stockees_t de la semaine t-1 "
        "(0 en semaine 1) ; olives_stockees_t vaut 0 la dernière semaine."),
    "personnel.csv/lignes_max": (
        "nb_lignes de l'huilerie si postes_non_couverts = 0 ; sinon "
        "floor((permanents + saisonniers + interimaires) / postes_par_ligne_jour), arrondi vers le bas, "
        "peut valoir 0. M3 lit cette valeur pour la boucle 2."),
    "tournees.csv/charge_t": (
        "quantité LIVRÉE au client « vers » (t) ; 0 sur le dernier trajet de retour au dépôt."),
}

# Colonnes texte (toutes les autres sont numériques et doivent être >= 0).
COLONNES_TEXTE: set[str] = {
    "id_site", "ville", "id_zone", "id_qualite", "id_produit", "id_format", "id_ligne", "id_marche",
    "id_port", "chemin", "de", "vers", "nom", "formats", "produits", "id_noeud", "id_client",
}

# --- Fichiers de données de référence (partie C3) ---------------------------
DONNEES: dict[str, list[str]] = {
    "zones.csv": ["id_zone", "nom", "lat", "lon", "prevision_olives_t", "apport_t"],
    "recolte.csv": ["id_zone", "semaine", "olives_t"],
    "sites_candidats.csv": ["id_site", "ville", "lat", "lon", "capacite_t_jour", "nb_lignes", "cout_fixe_dt"],
    "qualites.csv": ["id_qualite", "acidite_pct", "part_fraiches", "part_stockees"],
    "produits.csv": ["id_produit", "nom", "acidite_max_pct", "prix_vrac_dt_t"],
    "formats.csv": ["id_format", "nom", "cout_emballage_dt_t"],
    "lignes_conditionnement.csv": ["id_ligne", "formats", "capacite_t_sem", "id_site"],
    "marches.csv": ["id_marche", "nom", "demande_t_sem", "contrat_min_t_sem", "formats", "produits",
                    "transport_dt_t"],
    "prix_marches.csv": ["id_marche", "id_format", "prix_dt_t"],
    "ports.csv": ["id_port", "nom", "lat", "lon", "capacite_t_sem", "frais_dt_t", "id_noeud"],
    "fret.csv": ["id_port", "id_marche", "fret_dt_t"],
    "noeuds.csv": ["id_noeud", "nom", "lat", "lon"],
    "arcs_routiers.csv": ["de", "vers", "distance_km"],
    "clients.csv": ["id_client", "nom", "lat", "lon", "part_demande", "debut_min", "fin_min"],
}

# --- Identifiants (partie B2) -----------------------------------------------
IDENTIFIANTS: dict[str, set] = {
    "id_zone": {f"Z{i:02d}" for i in range(1, 13)},
    "id_site": {f"S{i:02d}" for i in range(1, 9)},
    "id_qualite": {"Q1", "Q2", "Q3"},
    "id_produit": {"EV", "V", "VC"},
    "id_format": {"BT", "BD", "VR"},
    "id_ligne": {"LC1", "LC2"},
    "id_marche": {"TN", "IT", "ES", "FR", "US", "CN"},
    "id_port": {"P1", "P2", "P3"},
    "id_client": {f"C{i:02d}" for i in range(1, 13)},
    "id_noeud": {f"N{i:02d}" for i in range(1, 16)},
    "semaine": {1, 2, 3, 4, 5, 6},
}
# Dans tournees.csv, « de » et « vers » sont un client ou le dépôt (usine S04).
# id_camion est un entier de 1 à params["camions"] (vérifié par le validateur).

STATUTS: set[str] = {"optimal", "faisable", "infaisable"}
STATUT_MOCK = "mock"

# Format de metrics.json (partie B5).
CLES_METRICS: list[str] = ["module", "statut", "objectif", "temps_resolution_s", "nb_variables",
                           "nb_contraintes", "indicateurs", "hypotheses"]


class ContractError(ValueError):
    """Un fichier ne respecte pas le contrat de données."""


def colonnes_attendues(fichier: str) -> list[str]:
    """Colonnes exactes d'un fichier du contrat (sorties) ou de data/ (données)."""
    if fichier in CONTRACT:
        return CONTRACT[fichier]
    if fichier in DONNEES:
        return DONNEES[fichier]
    raise ContractError(f"« {fichier} » n'est ni dans le contrat (partie D) ni dans les données (partie C3).")


def check_columns(df, fichier: str) -> None:
    """Vérifie que df a exactement les colonnes du contrat, dans l'ordre.

    Lève ContractError avec un message clair sinon.
    """
    attendues = colonnes_attendues(fichier)
    presentes = list(df.columns)
    if presentes == attendues:
        return
    manquantes = [c for c in attendues if c not in presentes]
    en_trop = [c for c in presentes if c not in attendues]
    morceaux = []
    if manquantes:
        morceaux.append("colonne(s) manquante(s) : " + ", ".join(manquantes))
    if en_trop:
        morceaux.append("colonne(s) en trop : " + ", ".join(en_trop))
    if not morceaux:
        morceaux.append("ordre des colonnes incorrect, attendu : " + ", ".join(attendues))
    raise ContractError(f"{fichier} : " + " ; ".join(morceaux))
