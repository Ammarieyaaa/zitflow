"""Met à jour une case du tableau d'avancement du README, sans risquer de casser le tableau.

Usage :
    python tools/avancement.py <membre 1-9> <livrable> <a_faire|fini|retard>
    python tools/avancement.py --liste          (affiche les identifiants de livrables)

Exemples :
    python tools/avancement.py 4 test fini
    python tools/avancement.py 5 moteur retard

Seule l'icône de la case visée change ; le reste du README est conservé à l'identique.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

README = Path(__file__).resolve().parent.parent / "README.md"

# Livrables communs (colonnes 1 à 3 du tableau), puis livrables propres à chaque membre (colonnes 4 à 6).
COMMUNS = ["lecture", "test", "rapport"]
PROPRES: dict[int, list[str]] = {
    1: ["streamlit", "module", "import"],
    2: ["donnees", "module", "sources"],
    3: ["module", "validateur"],
    4: ["module", "tableau"],
    5: ["module", "moteur", "scenarios"],
    6: ["gabarit", "module", "assemblage"],
    7: ["module", "orchestrateur", "boucles"],
    8: ["carte", "module"],
    9: ["conflits", "module", "readme"],
}

_BASE = "https://api.iconify.design/lucide/{nom}.svg?color=%23{couleur}&width=16&height=16"
ICONES: dict[str, str] = {
    statut: f'<img src="{_BASE.format(nom=nom, couleur=couleur)}" width="16" height="16" align="top"/>'
    for statut, (nom, couleur) in {"a_faire": ("circle", "9e9e9e"),
                                   "fini": ("circle-check", "2e7d32"),
                                   "retard": ("circle-alert", "d62728")}.items()
}
_ICONE_STATUT = re.compile(
    r'<img src="https://api\.iconify\.design/lucide/circle(?:-check|-alert)?\.svg\?color=%23[0-9a-f]{6}'
    r'&width=16&height=16" width="16" height="16" align="top"/>')
_TITRE_SECTION = "## c) Tableau d'avancement"


def livrables(membre: int) -> list[str]:
    """Identifiants des livrables d'un membre, dans l'ordre des colonnes du tableau."""
    if membre not in PROPRES:
        raise ValueError(f"Membre {membre} inconnu : choisir un numéro de 1 à 9.")
    return COMMUNS + PROPRES[membre]


def statut_de(cellule: str) -> str:
    for statut, icone in ICONES.items():
        if icone in cellule:
            return statut
    raise ValueError("aucune icône de statut dans cette case")


def mettre_a_jour(membre: int, livrable: str, statut: str, chemin: Path = README) -> tuple[str, str]:
    """Change l'icône d'une case. Renvoie (ancien statut, nouveau statut)."""
    if statut not in ICONES:
        raise ValueError(f"Statut « {statut} » inconnu : a_faire, fini ou retard.")
    ids = livrables(membre)
    if livrable not in ids:
        raise ValueError(f"Livrable « {livrable} » inconnu pour le membre {membre} : {', '.join(ids)}.")
    colonne = 2 + ids.index(livrable)  # cellules[0] = vide, [1] = numéro du membre

    with open(chemin, encoding="utf-8", newline="") as f:
        texte = f.read()
    lignes = texte.splitlines(keepends=True)
    try:
        debut = next(i for i, l in enumerate(lignes) if l.startswith(_TITRE_SECTION))
    except StopIteration:
        raise ValueError(f"Section « {_TITRE_SECTION} » introuvable dans {chemin.name}.") from None
    cibles = [i for i in range(debut, len(lignes)) if lignes[i].startswith(f"| {membre} |")]
    if not cibles:
        raise ValueError(f"Ligne du membre {membre} introuvable dans le tableau d'avancement.")
    i = cibles[0]

    fin_ligne = lignes[i][len(lignes[i].rstrip("\r\n")):]
    cellules = lignes[i].rstrip("\r\n").split("|")
    ancien = statut_de(cellules[colonne])
    cellules[colonne] = _ICONE_STATUT.sub(ICONES[statut], cellules[colonne], count=1)
    lignes[i] = "|".join(cellules) + fin_ligne

    with open(chemin, "w", encoding="utf-8", newline="") as f:
        f.write("".join(lignes))
    return ancien, statut


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Met à jour une case du tableau d'avancement du README.")
    parser.add_argument("membre", nargs="?", type=int, help="numéro du membre (1 à 9)")
    parser.add_argument("livrable", nargs="?", help="identifiant du livrable (voir --liste)")
    parser.add_argument("statut", nargs="?", choices=list(ICONES), help="a_faire, fini ou retard")
    parser.add_argument("--liste", action="store_true", help="affiche les identifiants de livrables")
    args = parser.parse_args(argv)

    if args.liste:
        for m in PROPRES:
            print(f"Membre {m} : {', '.join(livrables(m))}")
        return 0
    if args.membre is None or args.livrable is None or args.statut is None:
        parser.error("il faut donner : membre livrable statut (ou --liste)")
    try:
        ancien, nouveau = mettre_a_jour(args.membre, args.livrable, args.statut)
    except ValueError as e:
        print(f"Erreur : {e}")
        return 2
    print(f"Membre {args.membre}, {args.livrable} : {ancien} -> {nouveau} (README.md mis à jour)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
