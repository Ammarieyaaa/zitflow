# M3 – Planification de la production (PLM)

**Responsable : Membre 3** · Tâche commune : 3 — Validateur de contrat + tests

> Fiche recopiée de la partie E du PDF (`docs/ZitFlow_Document_Detaille.pdf`). En cas de doute, le PDF fait foi.
> Signature imposée : `run(scenario="reference", params=None) -> dict` (remplace celle de la partie B4).

## Mes deadlines

| Livrable | Deadline |
| -------- | -------- |
| Cloner + installer + lire les parties A à D et sa fiche | sam 5, 23h |
| Test à la main de son module réussi | dim 6, 23h |
| Sa partie du rapport (modèle + limites) + son bloc du compte rendu (photo, nom, contribution) | mar 8, 23h |
| Module terminé | lun 7, 18h |
| Validateur complet + 9 tests pytest | mar 8, 18h |

## Mission

Décider chaque semaine combien d'olives triturer tout de suite, combien garder une semaine, et combien de lignes lancer dans chaque huilerie. Garder les olives coûte moins de lancements mais dégrade la qualité.

## Entrées

- collecte.csv (M2)
- huileries_ouvertes.csv (M1)
- personnel.csv (lignes_max, boucle 2)
- data/qualites.csv
- data/produits.csv
- data/parametres.json

## Modèle mathématique

**Ensembles** : S+ huileries ouvertes, T semaines, Q qualités.

**Paramètres** : R_st olives reçues (t) ; ρ = 0,20 (`rendement`) ; α0_q parts de qualité pour olives fraîches ; α1_q pour olives stockées (qualites.csv) ; v_q valeur de l'huile de qualité q (Q1 ≈ 12 000, Q2 ≈ 10 000, Q3 ≈ 8 500 DT/t) ; K = 6 000 DT par ligne et par semaine ; c = 45 DT/t ; h = 15 DT/t ; capL_s = Cap_s / nb_lignes × 7 (t/semaine par ligne) ; W_st lignes maximum (nb_lignes ou valeur de M4).

**Variables** : P0_st ≥ 0 olives triturées fraîches ; P1_st ≥ 0 olives stockées triturées ; S_st ≥ 0 olives mises en stock ; w_st ∈ {0, 1, 2} entier, lignes lancées.

**Fonction objectif** : `Min Σ (K·w_st + c·(P0_st + P1_st) + h·S_st) − Σ_q v_q·ρ·(α0_q·P0_st + α1_q·P1_st)`

**Contraintes** :

- (1) P0_st + S_st = R_st (les olives reçues sont triturées ou stockées).
- (2) P1_st = S_s,t−1, avec P1_s1 = 0 (on triture la semaine suivante ce qui a été stocké).
- (3) S_s6 = 0 (rien en stock à la fin).
- (4) P0_st + P1_st ≤ capL_s·w_st (capacité des lignes lancées).
- (5) w_st ≤ W_st (lignes disponibles, réduites par la boucle 2).

## Sortie

production.csv (huile par qualité = ρ·(α0·P0 + α1·P1)), metrics.json.

### Conventions du groupe (contrat, `common/contract.py` → CONVENTIONS)

- **`olives_stockees_t` = olives MISES EN STOCK la semaine t** (S_st : stock de fin de semaine, convention lot-sizing). Les olives stockées triturées la semaine t (P1_st) valent `olives_stockees_t` de la semaine t−1 (0 en semaine 1) ; `olives_stockees_t` vaut 0 la dernière semaine. Donc : `olives_fraiches_t` + `olives_stockees_t` = olives reçues (contrainte 1).
- **Boucle 2** : M3 lit `lignes_max` dans `personnel.csv` (sortie de M4) et l'utilise comme W_st. Règle écrite par M4 : `lignes_max` = `nb_lignes` de l'huilerie si `postes_non_couverts` = 0 ; sinon `floor((permanents + saisonniers + interimaires) / postes_par_ligne_jour)`, arrondi vers le bas (peut valoir 0).

Colonnes exactes : voir `common/contract.py` (CONTRACT). Fichiers écrits dans `outputs/<scenario>/m3_production/`.

## Page de l'application

Lignes lancées par huilerie et par semaine (carte de chaleur), huile produite par qualité (barres empilées). → `app/pages/3_M3_Production.py`

## Test à la main

1 huilerie, R = (100, 0), une ligne de 60 t/semaine, W = 1. Attendu : 60 t triturées fraîches en semaine 1, 40 t stockées, triturées en semaine 2, une ligne lancée chaque semaine. Huile : 12 t en semaine 1 (dont 6,6 t de Q1) et 8 t en semaine 2 (dont 2 t de Q1).

Écrit en pytest dans `modules/m3_production/tests/test_m3.py` (marqué `skip` : retirer le `skip` quand le modèle marche).

## Résultat de référence

≈ 3 058 t d'huile ; aucune olive stockée dans le cas de référence (les lignes suffisent). Le stockage apparaît dans les scénarios « manque de main-d'œuvre » et « panne ». Taille : 96 variables, 76 contraintes.

## Pièges à éviter

Mettre w en continu (ce n'est plus un PLM) ; oublier ρ ; oublier S_s6 = 0 (dernière semaine de l'horizon).

## Extension (si le temps le permet)

Deux types de lignes (rapide et lente) ; coût de nettoyage.

## Ressources

Lot-sizing : livre de Pedroso et Kubo (lotsizing.py) ; Gurobi modeling-examples « Factory Planning ».

## Comment travailler

1. Écrire le modèle sur papier à partir de cette fiche.
2. Coder `resoudre(donnees, params)` dans `optimizer.py`, avec :
   `donnees = {"collecte": DataFrame (colonnes de collecte.csv), "huileries": DataFrame (huileries_ouvertes.csv), "qualites": DataFrame, "produits": DataFrame, "lignes_max": {(id_site, semaine): W} ou None, "semaines": [1, ..., 6]}`
3. Faire passer le test à la main : `pytest modules/m3_production`
4. Coder `run()` : lire les entrées, appeler `resoudre`, écrire les sorties et `metrics.json`.
5. Lancer seul : `python -m modules.m3_production.optimizer` puis la chaîne : `python -m orchestrator.run_all reference`
6. Vérifier : `python tools/validate_contract.py reference` et `pytest`.
7. Pull Request en cochant ma ligne dans le tableau d'avancement du README ; dès que la CI est verte, je la fusionne moi-même (`gh pr merge --squash --delete-branch`). Conflit de fusion : demander l'aide du membre 9.
