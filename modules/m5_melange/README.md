# M5 – Mélange des huiles (PL)

**Responsable : Membre 5** · Tâche commune : 5 — Moteur de scénarios

> Fiche recopiée de la partie E du PDF (`docs/ZitFlow_Document_Detaille.pdf`). En cas de doute, le PDF fait foi.
> Signature imposée : `run(scenario="reference", params=None) -> dict` (remplace celle de la partie B4).

## Mes deadlines

| Livrable | Deadline |
| -------- | -------- |
| Cloner + installer + lire les parties A à D et sa fiche | sam 5, 23h |
| Test à la main de son module réussi | dim 6, 23h |
| Sa partie du rapport (modèle + limites) + son bloc du compte rendu (photo, nom, contribution) | mar 8, 23h |
| Module terminé | lun 7, 20h |
| Moteur de scénarios | mar 8, 14h |
| 8 scénarios lancés | mar 8, 23h |

## Mission

Décider chaque semaine quelle quantité de chaque qualité, venant de chaque huilerie, entre dans chaque produit, pour maximiser la valeur tout en respectant l'acidité maximale de chaque produit.

## Entrées

- production.csv (M3)
- data/produits.csv
- data/qualites.csv
- sites (distance à l'usine de Sousse, S04)
- data/parametres.json

## Modèle mathématique

**Ensembles** : S+ huileries, Q qualités, P produits (EV, V, VC), T semaines.

**Paramètres** : H_sqt huile disponible (t) ; a_q acidité (%) ; A_p acidité maximale ; π_p prix (DT/t, `prix_vrac_dt_t`) ; δ_s distance jusqu'à l'usine ; c = 0,15 DT/t·km (`cout_tkm_huile`).

**Variables** : x_sqpt ≥ 0 tonnes de qualité q de l'huilerie s mises dans le produit p la semaine t.

**Fonction objectif** : `Max Σ (π_p − c·δ_s)·x_sqpt`

**Contraintes** :

- (1) Σ_p x_sqpt ≤ H_sqt (on ne mélange que l'huile disponible).
- (2) Σ_s,q a_q·x_sqpt ≤ A_p·Σ_s,q x_sqpt (acidité moyenne du produit ≤ son maximum : c'est la forme linéaire de la moyenne pondérée).

## Sortie

melange.csv, produits_finis.csv (avec l'acidité obtenue), metrics.json.

Colonnes exactes : voir `common/contract.py` (CONTRACT). Fichiers écrits dans `outputs/<scenario>/m5_melange/`.

## Page de l'application

Composition de chaque produit (camembert ou barres), acidité obtenue comparée à la norme, valeur totale. → `app/pages/5_M5_Melange.py`

## Test à la main

Lot A 10 t à 0,4 %, lot B 15 t à 1,2 %, EV ≤ 0,8 %. La contrainte devient x_B ≤ x_A : au plus 10 t de B dans l'EV. Attendu : 20 t d'EV (10 A + 10 B) et 5 t de B en vierge.

Écrit en pytest dans `modules/m5_melange/tests/test_m5.py` (marqué `skip` : retirer le `skip` quand le modèle marche).

## Résultat de référence

EV ≈ 2 548 t (83 %), V ≈ 510 t, VC 0. Cohérent avec les 83,5 % d'extra vierge à l'export [9]. Taille : 216 variables, 90 contraintes.

## Pièges à éviter

Écrire la contrainte avec une division (non linéaire) ; oublier que la catégorie dépend aussi du goût (à écrire dans les limites).

## Extension (si le temps le permet)

Deuxième critère de qualité (polyphénols) ; huiles biologiques séparées.

## Ressources

Gurobi modeling-examples « Food Manufacture » (mélange d'huiles).

## Comment travailler

1. Écrire le modèle sur papier à partir de cette fiche.
2. Coder `resoudre(donnees, params)` dans `optimizer.py`, avec :
   `donnees = {"production": DataFrame (colonnes de production.csv), "qualites": DataFrame, "produits": DataFrame, "distances_usine": {id_site: km}}`
3. Faire passer le test à la main : `pytest modules/m5_melange`
4. Coder `run()` : lire les entrées, appeler `resoudre`, écrire les sorties et `metrics.json`.
5. Lancer seul : `python -m modules.m5_melange.optimizer` puis la chaîne : `python -m orchestrator.run_all reference`
6. Vérifier : `python tools/validate_contract.py reference` et `pytest`.
7. Pull Request en cochant ma ligne dans le tableau d'avancement du README ; dès que la CI est verte, je la fusionne moi-même (`gh pr merge --squash --delete-branch`). Conflit de fusion : demander l'aide du membre 9.
