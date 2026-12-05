# M6 – Conditionnement (PLM)

**Responsable : Membre 6** · Tâche commune : 6 — Rapport complet + compte rendu

> Fiche recopiée de la partie E du PDF (`docs/ZitFlow_Document_Detaille.pdf`). En cas de doute, le PDF fait foi.
> Signature imposée : `run(scenario="reference", params=None) -> dict` (remplace celle de la partie B4).

## Mes deadlines

| Livrable | Deadline |
| -------- | -------- |
| Cloner + installer + lire les parties A à D et sa fiche | sam 5, 23h |
| Test à la main de son module réussi | dim 6, 23h |
| Sa partie du rapport (modèle + limites) + son bloc du compte rendu (photo, nom, contribution) | mar 8, 23h |
| Gabarit du rapport + schéma d'architecture | dim 6, 23h |
| Module terminé | lun 7, 22h |
| Rapport + compte rendu assemblés | mer 9, 20h |

## Mission

Décider chaque semaine combien de chaque produit mettre en bouteilles, en bidons ou en vrac, et quel format faire tourner sur chaque ligne de l'usine.

## Entrées

- produits_finis.csv (M5)
- data/formats.csv
- data/lignes_conditionnement.csv
- data/marches.csv (objectifs par format)
- data/parametres.json

## Modèle mathématique

**Ensembles** : P produits, F formats (BT, BD, VR), L lignes (LC1, LC2), T semaines.

**Paramètres** : V_pt volume de produit (t) ; e_f coût d'emballage (DT/t) ; C_l capacité (t/semaine) ; G = 1 500 DT par ligne réglée (`cout_changement_format_dt`) ; D_f objectif par format (somme des demandes des marchés qui acceptent ce format : BT 160 t, BD 25 t) ; μ = 3 000 DT/t d'objectif manqué (`penalite_format_manque_dt_t`).

**Variables** : b_pft ≥ 0 volume conditionné ; z_lft ∈ {0,1} la ligne l est réglée sur le format f ; m_ft ≥ 0 manque par rapport à l'objectif.

**Fonction objectif** : `Min Σ e_f·b_pft + G·Σ z_lft + μ·Σ m_ft`

**Contraintes** :

- (1) Σ_f b_pft = V_pt (tout le produit est conditionné).
- (2) Σ_p b_pft ≤ Σ_l C_l·z_lft pour BT et BD (capacité des lignes réglées).
- (3) Σ_p b_pft + m_ft ≥ D_f pour BT et BD.
- (4) Σ_f z_lft ≤ 1 (un seul format par ligne et par semaine) ; z_lft = 0 si la ligne ne sait pas faire ce format.
- (5) b_VC,BT,t = b_VC,BD,t = 0 (la vierge courante part en vrac).

## Sortie

conditionnement.csv, lignes_format.csv, metrics.json.

Colonnes exactes : voir `common/contract.py` (CONTRACT). Fichiers écrits dans `outputs/<scenario>/m6_conditionnement/`.

## Page de l'application

Planning des lignes (tableau semaine × ligne), volumes par format, objectif manqué. → `app/pages/6_M6_Conditionnement.py`

## Test à la main

1 semaine, V_EV = 200 t, D_BT = 160, LC1 120 t (BT ou BD), LC2 150 t (BD). Attendu : LC1 sur BT (120 t de bouteilles), 40 t de manque, le reste en vrac (aucun bidon s'il n'y a pas d'objectif bidon).

Écrit en pytest dans `modules/m6_conditionnement/tests/test_m6.py` (marqué `skip` : retirer le `skip` quand le modèle marche).

## Résultat de référence

240 t de bouteilles manquantes sur 6 semaines (LC1 limitée à 120 t/semaine pour 160 t demandées) : c'est un goulot d'étranglement, testé dans le scénario « 2e ligne d'embouteillage ». Taille : 108 variables, 78 contraintes.

## Pièges à éviter

Oublier que la ligne doit être réglée (z) pour produire ; mettre de la VC en bouteille.

## Extension (si le temps le permet)

Stock d'emballages ; troisième ligne.

## Ressources

Lot-sizing avec coûts de changement (cours) ; livre de Pedroso et Kubo.

## Comment travailler

1. Écrire le modèle sur papier à partir de cette fiche.
2. Coder `resoudre(donnees, params)` dans `optimizer.py`, avec :
   `donnees = {"produits_finis": DataFrame, "formats": DataFrame, "lignes": DataFrame (lignes_conditionnement.csv), "objectifs": {id_format: t/semaine}}`
3. Faire passer le test à la main : `pytest modules/m6_conditionnement`
4. Coder `run()` : lire les entrées, appeler `resoudre`, écrire les sorties et `metrics.json`.
5. Lancer seul : `python -m modules.m6_conditionnement.optimizer` puis la chaîne : `python -m orchestrator.run_all reference`
6. Vérifier : `python tools/validate_contract.py reference` et `pytest`.
7. Pull Request en cochant ma ligne dans le tableau d'avancement du README ; dès que la CI est verte, je la fusionne moi-même (`gh pr merge --squash --delete-branch`). Conflit de fusion : demander l'aide du membre 9.
