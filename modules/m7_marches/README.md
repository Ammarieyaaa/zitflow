# M7 – Allocation aux marchés (PL)

**Responsable : Membre 7** · Tâche commune : 7 — Orchestrateur + boucles de rétroaction

> Fiche recopiée de la partie E du PDF (`docs/ZitFlow_Document_Detaille.pdf`). En cas de doute, le PDF fait foi.
> Signature imposée : `run(scenario="reference", params=None) -> dict` (remplace celle de la partie B4).

## Mes deadlines

| Livrable | Deadline |
| -------- | -------- |
| Cloner + installer + lire les parties A à D et sa fiche | sam 5, 23h |
| Test à la main de son module réussi | dim 6, 23h |
| Sa partie du rapport (modèle + limites) + son bloc du compte rendu (photo, nom, contribution) | mar 8, 23h |
| Module terminé | lun 7, 22h |
| Orchestrateur v1 (chaîne complète) | lun 7, 23h |
| Boucles 1 et 2 (aidé par le membre 8) | mar 8, 18h |

## Mission

Décider chaque semaine quelle quantité de chaque produit, dans chaque format, vendre sur chaque marché, pour maximiser la marge en respectant la demande et les contrats.

## Entrées

- conditionnement.csv (M6)
- data/marches.csv
- data/prix_marches.csv
- data/produits.csv
- data/parametres.json

## Modèle mathématique

**Ensembles** : P produits, F formats, M marchés, T semaines.

**Paramètres** : B_pft volumes conditionnés ; D_m demande ; C_m contrat minimum ; p_fm prix (`common.io.prix_vente(id_produit, id_format, id_marche)` : prix vrac du produit pour VR, prix_marches.csv sinon) ; τ_m transport ; κ = 10 DT/t de stock par semaine (`cout_stock_huile_dt_t`) ; π_manque = 20 000 DT/t (`penalite_manque_contrat_dt_t`).

**Variables** : v_pfmt ≥ 0 vendu ; st_pft ≥ 0 stock fin de semaine ; sl_mt ≥ 0 manque sur contrat.

**Fonction objectif** : `Max Σ (p_fm − τ_m)·v_pfmt − κ·Σ st_pft − π_manque·Σ sl_mt`

**Contraintes** :

- (1) Σ_m v_pfmt + st_pft = B_pft + st_pf,t−1 (bilan de stock).
- (2) Σ_p,f v_pfmt ≤ D_m (demande maximale).
- (3) Σ_p,f v_pfmt + sl_mt ≥ C_m (contrat minimum).
- (4) v_pfmt = 0 si le marché m n'accepte pas le format f ou le produit p (`common.io.vente_autorisee`).

## Sortie

ventes.csv, manques.csv (déclenche la boucle 1 si > 0), metrics.json (recette, marge).

Colonnes exactes : voir `common/contract.py` (CONTRACT). Fichiers écrits dans `outputs/<scenario>/m7_marches/`.

## Page de l'application

Ventes par marché (barres), recette totale, contrats honorés (vert/rouge). → `app/pages/7_M7_Marches.py`

## Test à la main

1 semaine, 100 t d'EV en bouteilles, FR demande 50 à 16 500 − 120, US demande 60 (contrat 30) à 17 000 − 260. Attendu : 60 t aux US (16 740 DT/t net), 40 t en France (16 380 DT/t net), aucun manque.

Écrit en pytest dans `modules/m7_marches/tests/test_m7.py` (marqué `skip` : retirer le `skip` quand le modèle marche).

## Résultat de référence

Tous les contrats honorés. Ventes sur 6 semaines : TN 150 t, IT 1 080 t, ES 813 t, FR 210 t, US 360 t, CN 150 t. Taille : 414 variables, 372 contraintes.

## Pièges à éviter

Oublier le stock d'une semaine à l'autre ; vendre de la VC en bouteille.

## Extension (si le temps le permet)

Prix qui baisse quand on vend plus (fonction linéaire par morceaux) ; quotas d'export vers l'UE.

## Ressources

Problème d'affectation / de transport (cours).

## Comment travailler

1. Écrire le modèle sur papier à partir de cette fiche.
2. Coder `resoudre(donnees, params)` dans `optimizer.py`, avec :
   `donnees = {"conditionnement": DataFrame, "marches": DataFrame (marches.csv), "prix_marches": DataFrame, "produits": DataFrame}`
3. Faire passer le test à la main : `pytest modules/m7_marches`
4. Coder `run()` : lire les entrées, appeler `resoudre`, écrire les sorties et `metrics.json`.
5. Lancer seul : `python -m modules.m7_marches.optimizer` puis la chaîne : `python -m orchestrator.run_all reference`
6. Vérifier : `python tools/validate_contract.py reference` et `pytest`.
7. Pull Request en cochant ma ligne dans le tableau d'avancement du README ; dès que la CI est verte, je la fusionne moi-même (`gh pr merge --squash --delete-branch`). Conflit de fusion : demander l'aide du membre 9.
