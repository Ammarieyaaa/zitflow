"""Tests de tools/avancement.py : une seule case change, le reste du README est intact."""
import shutil

import pytest

from tools.avancement import ICONES, PROPRES, README, livrables, main, mettre_a_jour


@pytest.fixture
def copie(tmp_path):
    chemin = tmp_path / "README.md"
    shutil.copyfile(README, chemin)
    return chemin


def _lignes(chemin):
    with open(chemin, encoding="utf-8", newline="") as f:
        return f.read().splitlines(keepends=True)


def test_une_seule_case_change(copie):
    # Point de départ fixé par le test : ne dépend pas de l'état réel du tableau
    mettre_a_jour(4, "module", "a_faire", copie)
    avant = _lignes(copie)
    assert mettre_a_jour(4, "module", "fini", copie) == ("a_faire", "fini")
    apres = _lignes(copie)
    differences = [i for i, (a, b) in enumerate(zip(avant, apres)) if a != b]
    assert len(avant) == len(apres) and len(differences) == 1
    ligne_avant, ligne_apres = avant[differences[0]], apres[differences[0]]
    assert ligne_apres.startswith("| 4 |")
    cellules_avant, cellules_apres = ligne_avant.split("|"), ligne_apres.split("|")
    changees = [k for k, (a, b) in enumerate(zip(cellules_avant, cellules_apres)) if a != b]
    assert changees == [2 + livrables(4).index("module")]
    assert ICONES["fini"] in cellules_apres[changees[0]]
    assert "Module M4" in cellules_apres[changees[0]]  # le texte de la case est conservé


def test_aller_retour_rend_le_fichier_identique(copie):
    # Revenir à l'état d'origine de la case, quel qu'il soit (a_faire ou fini)
    mettre_a_jour(5, "moteur", "a_faire", copie)
    original = copie.read_bytes()
    mettre_a_jour(5, "moteur", "retard", copie)
    mettre_a_jour(5, "moteur", "a_faire", copie)
    assert copie.read_bytes() == original


@pytest.mark.parametrize("membre", list(PROPRES))
def test_chaque_livrable_de_chaque_membre_est_trouve(copie, membre):
    for livrable in livrables(membre):
        assert mettre_a_jour(membre, livrable, "fini", copie)[1] == "fini"


@pytest.mark.parametrize("args", [(0, "test", "fini"), (4, "carte", "fini"), (4, "test", "termine")])
def test_erreurs_claires(copie, args):
    with pytest.raises(ValueError):
        mettre_a_jour(*args, chemin=copie)


def test_ligne_de_commande_refuse_un_livrable_inconnu(capsys):
    assert main(["3", "page", "fini"]) == 2
    assert "inconnu" in capsys.readouterr().out
