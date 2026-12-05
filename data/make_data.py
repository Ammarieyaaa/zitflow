"""Génère toutes les données de référence de ZitFlow (partie C3 du document).

Usage : python data/make_data.py

Crée les CSV de data/ avec EXACTEMENT les valeurs du document, puis les charge
dans data/zitflow.sqlite (une table par fichier). Contrôles à la fin :
total des apports = 15 626 t, somme des parts clients = 100 %, 20 arcs routiers.

Responsable : Membre 2 (tâche commune 2). Fichier partagé : proposer les changements par issue.
"""
from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

import pandas as pd

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from common.contract import DONNEES, check_columns  # noqa: E402
from common.io import load_params  # noqa: E402

DATA = RACINE / "data"

# --- zones.csv (C3) : id, gouvernorat, lat, lon, prévision 2026/27 (t olives) ---
ZONES = [
    ("Z01", "Sidi Bouzid", 35.038, 9.484, 350000),
    ("Z02", "Sfax", 34.740, 10.760, 275000),
    ("Z03", "Kairouan", 35.678, 10.096, 275000),
    ("Z04", "Mahdia", 35.504, 11.062, 111000),
    ("Z05", "Kasserine", 35.167, 8.836, 100000),
    ("Z06", "Sousse", 35.826, 10.636, 90000),
    ("Z07", "Nabeul", 36.456, 10.735, 86600),
    ("Z08", "Monastir", 35.777, 10.826, 82000),
    ("Z09", "Zaghouan", 36.403, 10.143, 60000),
    ("Z10", "Siliana", 36.085, 9.371, 53000),
    ("Z11", "Gabès", 33.881, 10.098, 50000),
    ("Z12", "Médenine", 33.354, 10.505, 30000),
]

# --- sites_candidats.csv (C3) ---
SITES = [
    ("S01", "Sfax", 34.740, 10.760, 120, 2, 220000),
    ("S02", "Sidi Bouzid", 35.038, 9.484, 120, 2, 200000),
    ("S03", "Kairouan", 35.678, 10.096, 100, 2, 180000),
    ("S04", "Sousse", 35.826, 10.636, 80, 2, 170000),
    ("S05", "Mahdia", 35.504, 11.062, 70, 2, 150000),
    ("S06", "Monastir", 35.777, 10.826, 70, 2, 150000),
    ("S07", "Nabeul", 36.456, 10.735, 60, 2, 140000),
    ("S08", "Gabès", 33.881, 10.098, 60, 2, 130000),
]

# --- qualites.csv : acidité (%), part si olives fraîches, part si olives stockées 1 semaine ---
QUALITES = [("Q1", 0.4, 0.55, 0.25), ("Q2", 1.2, 0.30, 0.40), ("Q3", 2.8, 0.15, 0.35)]

# --- produits.csv : acidité max (%), prix vrac (DT/t) ---
PRODUITS = [("EV", "extra vierge", 0.8, 12000), ("V", "vierge", 2.0, 10000),
            ("VC", "vierge courante", 3.3, 8500)]

# --- formats.csv : coût d'emballage (DT/t) ---
FORMATS = [("BT", "bouteille 1 L", 1320), ("BD", "bidon 5 L", 660), ("VR", "vrac", 30)]

# --- lignes_conditionnement.csv : formats possibles, capacité (t/semaine), usine ---
LIGNES = [("LC1", "BT;BD", 120, "S04"), ("LC2", "BD", 150, "S04")]

# --- marches.csv : demande et contrat minimum (t/semaine), formats, produits, transport (DT/t) ---
MARCHES = [
    ("TN", "Tunisie", 25, 15, "BT;BD", "EV;V", 40),
    ("IT", "Italie", 180, 100, "VR", "EV;V;VC", 90),
    ("ES", "Espagne", 140, 80, "VR", "EV;V;VC", 110),
    ("FR", "France", 50, 0, "BT", "EV", 120),
    ("US", "États-Unis", 60, 30, "BT", "EV", 260),
    ("CN", "Chine", 25, 0, "BT", "EV", 320),
]

# --- prix_marches.csv : prix des produits conditionnés uniquement (le vrac = prix du produit) ---
PRIX_MARCHES = [("TN", "BT", 13500), ("TN", "BD", 12500), ("FR", "BT", 16500),
                ("US", "BT", 17000), ("CN", "BT", 17500)]

# --- noeuds.csv (C3, pour M8), dans l'ordre du document ---
NOEUDS = [
    ("N01", "Sousse", 35.826, 10.636), ("N02", "Monastir", 35.777, 10.826),
    ("N03", "Mahdia", 35.504, 11.062), ("N04", "El Jem", 35.296, 10.707),
    ("N05", "Sfax", 34.740, 10.760), ("N06", "Kairouan", 35.678, 10.096),
    ("N07", "Enfidha", 36.135, 10.381), ("N08", "Hammamet", 36.400, 10.616),
    ("N09", "Nabeul", 36.456, 10.735), ("N10", "Zaghouan", 36.403, 10.143),
    ("N11", "Tunis", 36.806, 10.181), ("N12", "Radès", 36.769, 10.276),
    ("N13", "Sidi Bouzid", 35.038, 9.484), ("N14", "Gabès", 33.881, 10.098),
    ("N15", "Msaken", 35.733, 10.580),
]

# --- ports.csv : capacité (t/semaine), frais de port (DT/t), nœud routier du port ---
PORTS = [("P1", "Sfax", 34.727, 10.770, 300, 25, "N05"),
         ("P2", "Sousse", 35.830, 10.645, 120, 30, "N01"),
         ("P3", "Radès", 36.800, 10.290, 400, 20, "N12")]

# --- fret.csv : fret maritime (DT/t) par port et par marché ---
FRET = {"P1": {"IT": 70, "ES": 95, "FR": 100, "US": 260, "CN": 300},
        "P2": {"IT": 75, "ES": 100, "FR": 105, "US": 270, "CN": 310},
        "P3": {"IT": 60, "ES": 85, "FR": 90, "US": 220, "CN": 280}}

# --- arcs_routiers.csv : 20 arcs (utilisables dans les deux sens), km du document ---
ARCS = [
    ("Sousse", "Monastir", 23.4), ("Sousse", "Msaken", 15.0), ("Msaken", "El Jem", 64.9),
    ("Monastir", "Mahdia", 48.2), ("Mahdia", "El Jem", 51.5), ("El Jem", "Sfax", 80.6),
    ("Sousse", "Kairouan", 66.9), ("Kairouan", "Sidi Bouzid", 117.3), ("Sidi Bouzid", "Sfax", 157.3),
    ("Sfax", "Gabès", 147.2), ("Sousse", "Enfidha", 53.7), ("Kairouan", "Enfidha", 74.0),
    ("Enfidha", "Hammamet", 47.1), ("Hammamet", "Nabeul", 16.0), ("Enfidha", "Zaghouan", 47.6),
    ("Zaghouan", "Tunis", 58.4), ("Hammamet", "Radès", 66.4), ("Radès", "Tunis", 12.2),
    ("Kairouan", "Zaghouan", 104.9), ("Sidi Bouzid", "Gabès", 182.6),
]

# --- clients.csv (C3, pour M9) : part de la demande, fenêtre en heures ---
CLIENTS = [
    ("C01", "Tunis Centre", 36.800, 10.180, 0.14, 8, 14),
    ("C02", "Tunis La Marsa", 36.878, 10.325, 0.08, 8, 16),
    ("C03", "Ariana", 36.860, 10.193, 0.08, 7, 15),
    ("C04", "Ben Arous", 36.753, 10.219, 0.08, 7, 15),
    ("C05", "Nabeul", 36.456, 10.735, 0.07, 6, 14),
    ("C06", "Hammamet", 36.400, 10.616, 0.07, 6, 14),
    ("C07", "Sousse Centre", 35.826, 10.636, 0.10, 6, 11),
    ("C08", "Sousse Sahloul", 35.840, 10.600, 0.07, 6, 11),
    ("C09", "Monastir", 35.777, 10.826, 0.07, 6, 12),
    ("C10", "Mahdia", 35.504, 11.062, 0.06, 7, 13),
    ("C11", "Kairouan", 35.678, 10.096, 0.08, 7, 14),
    ("C12", "Sfax", 34.740, 10.760, 0.10, 8, 16),
]
HEURE_ORIGINE = 6  # les minutes sont comptées depuis 6h00


def construire(params: dict) -> dict[str, pd.DataFrame]:
    """Construit tous les DataFrames de la partie C3."""
    t = {}
    t["zones.csv"] = pd.DataFrame(
        [(z, n, la, lo, p, round(p * params["part_groupe"], 3)) for z, n, la, lo, p in ZONES],
        columns=DONNEES["zones.csv"])
    profil = params["profil_recolte"]
    t["recolte.csv"] = pd.DataFrame(
        [(r.id_zone, s, round(r.apport_t * profil[s - 1], 3))
         for r in t["zones.csv"].itertuples() for s in range(1, len(profil) + 1)],
        columns=DONNEES["recolte.csv"])
    t["sites_candidats.csv"] = pd.DataFrame(SITES, columns=DONNEES["sites_candidats.csv"])
    t["qualites.csv"] = pd.DataFrame(QUALITES, columns=DONNEES["qualites.csv"])
    t["produits.csv"] = pd.DataFrame(PRODUITS, columns=DONNEES["produits.csv"])
    t["formats.csv"] = pd.DataFrame(FORMATS, columns=DONNEES["formats.csv"])
    t["lignes_conditionnement.csv"] = pd.DataFrame(LIGNES, columns=DONNEES["lignes_conditionnement.csv"])
    t["marches.csv"] = pd.DataFrame(MARCHES, columns=DONNEES["marches.csv"])
    t["prix_marches.csv"] = pd.DataFrame(PRIX_MARCHES, columns=DONNEES["prix_marches.csv"])
    t["ports.csv"] = pd.DataFrame(PORTS, columns=DONNEES["ports.csv"])
    t["fret.csv"] = pd.DataFrame([(p, m, v) for p, d in FRET.items() for m, v in d.items()],
                                 columns=DONNEES["fret.csv"])
    t["noeuds.csv"] = pd.DataFrame(NOEUDS, columns=DONNEES["noeuds.csv"])
    id_noeud = {nom: i for i, nom, _, _ in NOEUDS}
    t["arcs_routiers.csv"] = pd.DataFrame([(id_noeud[a], id_noeud[b], km) for a, b, km in ARCS],
                                          columns=DONNEES["arcs_routiers.csv"])
    t["clients.csv"] = pd.DataFrame(
        [(c, n, la, lo, p, (d - HEURE_ORIGINE) * 60, (f - HEURE_ORIGINE) * 60)
         for c, n, la, lo, p, d, f in CLIENTS],
        columns=DONNEES["clients.csv"])
    return t


def controler(t: dict[str, pd.DataFrame], params: dict) -> list[str]:
    """Contrôles demandés ; renvoie la liste des erreurs (vide si tout va bien)."""
    erreurs = []
    total_apport = t["zones.csv"]["apport_t"].sum()
    if abs(total_apport - 15626) > 1e-6:
        erreurs.append(f"total des apports = {total_apport} t (attendu 15 626 t)")
    total_recolte = t["recolte.csv"]["olives_t"].sum()
    if abs(total_recolte - 15626) > 0.01:
        erreurs.append(f"total de recolte.csv = {total_recolte:.3f} t (attendu 15 626 t)")
    if abs(sum(params["profil_recolte"]) - 1) > 1e-9:
        erreurs.append("le profil de récolte ne fait pas 100 %")
    parts = t["clients.csv"]["part_demande"].sum()
    if abs(parts - 1) > 1e-9:
        erreurs.append(f"somme des parts clients = {parts:.2%} (attendu 100 %)")
    if len(t["arcs_routiers.csv"]) != 20:
        erreurs.append(f"{len(t['arcs_routiers.csv'])} arcs routiers (attendu 20)")
    if len(t["noeuds.csv"]) != 15:
        erreurs.append(f"{len(t['noeuds.csv'])} nœuds (attendu 15)")
    for fichier, df in t.items():
        check_columns(df, fichier)
        if df.isna().any().any():
            erreurs.append(f"{fichier} contient une case vide")
    return erreurs


def main() -> int:
    params = load_params()
    tables = construire(params)
    for fichier, df in tables.items():
        df.to_csv(DATA / fichier, index=False, encoding="utf-8", lineterminator="\n")
    with sqlite3.connect(DATA / "zitflow.sqlite") as con:
        for fichier, df in tables.items():
            df.to_sql(fichier.removesuffix(".csv"), con, if_exists="replace", index=False)
    print(f"{len(tables)} fichiers CSV écrits dans data/ et chargés dans data/zitflow.sqlite")

    erreurs = controler(tables, params)
    print(f"Contrôle : total des apports = {tables['zones.csv']['apport_t'].sum():,.0f} t".replace(",", " "))
    print(f"Contrôle : somme des parts clients = {tables['clients.csv']['part_demande'].sum():.0%}")
    print(f"Contrôle : {len(tables['arcs_routiers.csv'])} arcs routiers")
    if erreurs:
        for e in erreurs:
            print("ERREUR :", e)
        return 1
    print("Tous les contrôles sont OK.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
