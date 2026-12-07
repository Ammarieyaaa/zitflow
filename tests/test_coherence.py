"""Tests des controles de coherence. Lancer : python -m pytest tests -v (racine du depot)."""
import pandas as pd

from tools import coherence

PARAMS = {"rendement": 0.2, "postes_par_ligne_jour": 12, "cap_camion_t": 10, "journee_min": 720}


def jeu_coherent():
    """2 semaines, 1 huilerie : tout est coherent."""
    prod = pd.DataFrame({
        "id_site": ["S01", "S01"], "semaine": [1, 2],
        "olives_fraiches_t": [100.0, 50.0], "olives_stockees_t": [0.0, 0.0],
        "lignes_lancees": [1, 1],
        "huile_Q1_t": [11.0, 5.5], "huile_Q2_t": [6.0, 3.0], "huile_Q3_t": [3.0, 1.5],
    })
    return {
        "huileries_ouvertes.csv": pd.DataFrame({"id_site": ["S01"], "nb_lignes": [2]}),
        "collecte.csv": pd.DataFrame({"id_zone": ["Z01", "Z01"], "id_site": ["S01", "S01"],
                                      "semaine": [1, 2], "olives_t": [100.0, 50.0]}),
        "production.csv": prod,
        "personnel.csv": pd.DataFrame({
            "id_site": ["S01", "S01"], "semaine": [1, 2], "postes_requis": [12, 12],
            "permanents": [10, 10], "saisonniers": [2, 2], "interimaires": [0, 0],
            "postes_non_couverts": [0, 0], "lignes_max": [2, 2]}),
        "melange.csv": pd.DataFrame({
            "id_site": ["S01"] * 6, "id_qualite": ["Q1", "Q2", "Q3"] * 2,
            "id_produit": ["EV", "V", "VC"] * 2, "semaine": [1, 1, 1, 2, 2, 2],
            "quantite_t": [11.0, 6.0, 3.0, 5.5, 3.0, 1.5]}),
        "produits_finis.csv": pd.DataFrame({
            "id_produit": ["EV", "V", "VC"] * 2, "semaine": [1, 1, 1, 2, 2, 2],
            "volume_t": [11.0, 6.0, 3.0, 5.5, 3.0, 1.5], "acidite_pct": [0.4, 1.2, 2.8] * 2}),
    }


def lancer(sorties, fictifs=frozenset()):
    return coherence.verifier_coherence(sorties, set(fictifs), PARAMS, "test", "data_inexistant")


def test_jeu_coherent():
    erreurs, avert, _ = lancer(jeu_coherent())
    assert erreurs == [] and avert == []


def test_huile_incoherente():
    s = jeu_coherent()
    s["production.csv"].loc[0, "huile_Q1_t"] = 15.0
    erreurs, _, _ = lancer(s)
    assert any("rendement" in e for e in erreurs)


def test_trop_d_olives_traitees_et_non_traitees():
    s = jeu_coherent()
    s["production.csv"].loc[1, "olives_fraiches_t"] = 20.0   # 30 t non traitees
    erreurs, avert, _ = lancer(s)
    assert any("non traitees" in a for a in avert)
    s["production.csv"].loc[1, "olives_fraiches_t"] = 80.0   # plus que recu
    erreurs, _, _ = lancer(s)
    assert any("olives recues" in e or "> olives" in e for e in erreurs)


def test_postes_requis_faux():
    s = jeu_coherent()
    s["personnel.csv"].loc[0, "postes_requis"] = 20
    erreurs, _, _ = lancer(s)
    assert any("postes_requis" in e for e in erreurs)


def test_melange_depasse_production():
    s = jeu_coherent()
    s["melange.csv"].loc[0, "quantite_t"] = 12.0
    erreurs, _, _ = lancer(s)
    assert any("M5" in e for e in erreurs)


def test_mock_ignore():
    s = jeu_coherent()
    s["production.csv"].loc[0, "huile_Q1_t"] = 99.0
    erreurs, _, ignores = lancer(s, fictifs={"production.csv"})
    assert erreurs == [] and "rendement en huile" in ignores


def test_types():
    df = pd.DataFrame({"semaine": [1, 2.5, 7], "lignes_lancees": [1, 2, 1]})
    erreurs = coherence.verifier_types(df, "production.csv")
    assert any("entier" in e for e in erreurs) and any("hors de" in e for e in erreurs)


def test_stock_final_non_nul_signale():
    s = jeu_coherent()
    s["production.csv"].loc[1, "olives_stockees_t"] = 10.0
    erreurs, _, _ = lancer(s)
    assert any("stock final" in e for e in erreurs)


def test_lignes_max_faux_quand_postes_non_couverts():
    s = jeu_coherent()
    s["personnel.csv"].loc[0, "postes_non_couverts"] = 2
    s["personnel.csv"].loc[0, "lignes_max"] = 2  # effectif = 12 -> floor(12/12)=1, pas 2
    erreurs, _, _ = lancer(s)
    assert any("lignes_max" in e for e in erreurs)


def test_ventes_cumulees_depassent_conditionnement_semaine_1():
    s = jeu_coherent()
    s["conditionnement.csv"] = pd.DataFrame({
        "id_produit": ["EV", "EV"], "id_format": ["BT", "BT"],
        "semaine": [1, 2], "volume_t": [5.0, 15.0],
    })
    s["ventes.csv"] = pd.DataFrame({
        "id_produit": ["EV", "EV"], "id_format": ["BT", "BT"],
        "id_marche": ["FR", "FR"], "semaine": [1, 2],
        "volume_t": [10.0, 10.0], "recette_dt": [165000.0, 165000.0],
    })
    erreurs, _, _ = lancer(s)
    assert any("M7" in e for e in erreurs)