# M4 – Planning du personnel (PLNE)

**Responsable : Membre 4** · Tâche commune : 4 — Tableau de bord + export Excel

> Fiche recopiée de la partie E du PDF (`docs/ZitFlow_Document_Detaille.pdf`). En cas de doute, le PDF fait foi.
> Signature imposée : `run(scenario="reference", params=None) -> dict` (remplace celle de la partie B4).

## Mes deadlines

| Livrable | Deadline |
| -------- | -------- |
| Cloner + installer + lire les parties A à D et sa fiche | sam 5, 23h |
| Test à la main de son module réussi | dim 6, 23h |
| Sa partie du rapport (modèle + limites) + son bloc du compte rendu (photo, nom, contribution) | mar 8, 23h |
| Module terminé | lun 7, 20h |
| Tableau de bord + export Excel | mar 8, 18h |

## Mission

Décider chaque semaine combien de saisonniers et d'intérimaires embaucher dans chaque huilerie pour couvrir les postes demandés par les lignes lancées.

## Entrées

- production.csv (lignes_lancees, M3)
- huileries_ouvertes.csv (M1)
- data/parametres.json

## Modèle mathématique

**Ensembles** : S+ huileries ouvertes, T semaines.

**Paramètres** : Req_st = 12 × lignes lancées (postes par jour, `postes_par_ligne_jour`) ; Perm = 10 permanents ; Pool = 30 saisonniers disponibles ; Imax = 6 intérimaires ; SMAG = 21,336 DT/jour ; c_I = 35 DT/jour ; π = 5 000 DT par poste non couvert (`penalite_poste_non_couvert`).

**Variables** : h_st ∈ ℕ saisonniers ; i_st ∈ ℕ intérimaires ; e_st ∈ ℕ postes non couverts.

**Fonction objectif** : `Min Σ 7·(SMAG·h_st + c_I·i_st) + π·e_st`

**Contraintes** :

- (1) Perm + h_st + i_st + e_st ≥ Req_st (tous les postes sont couverts ou signalés).
- (2) h_st ≤ Pool (saisonniers disponibles dans la région).
- (3) i_st ≤ Imax (intérimaires disponibles).

## Sortie

personnel.csv, metrics.json.

### Convention du groupe (contrat, `common/contract.py` → CONVENTIONS)

- `lignes_max` = `nb_lignes` de l'huilerie si `postes_non_couverts` = 0 ; sinon `floor((permanents + saisonniers + interimaires) / postes_par_ligne_jour)`, arrondi vers le bas (peut valoir 0).
- Cette valeur est relue par M3 pour la boucle 2 (moins de lignes autorisées quand des postes ne sont pas couverts).

Colonnes exactes : voir `common/contract.py` (CONTRACT). Fichiers écrits dans `outputs/<scenario>/m4_personnel/`.

## Page de l'application

Effectif par huilerie et par semaine, coût salarial, alerte si postes non couverts. → `app/pages/4_M4_Personnel.py`

## Test à la main

Req = 24, Perm = 10, Pool = 10, Imax = 6. Attendu : 10 saisonniers, 4 intérimaires, 0 poste non couvert ; coût = 7 × (21,336 × 10 + 35 × 4) = 2 473,52 DT.

Écrit en pytest dans `modules/m4_personnel/tests/test_m4.py` (marqué `skip` : retirer le `skip` quand le modèle marche).

## Résultat de référence

≈ 46 600 DT pour les 6 semaines, aucun poste non couvert. Taille : 72 variables, 72 contraintes.

## Pièges à éviter

Oublier les permanents ; mettre des variables continues (on n'embauche pas 2,4 personnes).

## Extension (si le temps le permet)

Compétences (ouvrier qualifié avec prime de technicité [11]) ; repos hebdomadaire.

## Ressources

Gurobi modeling-examples « Workforce Scheduling ».

## Comment travailler

1. Écrire le modèle sur papier à partir de cette fiche.
2. Coder `resoudre(donnees, params)` dans `optimizer.py`, avec :
   `donnees = {"production": DataFrame (colonnes de production.csv), "huileries": DataFrame (huileries_ouvertes.csv)}`
3. Faire passer le test à la main : `pytest modules/m4_personnel`
4. Coder `run()` : lire les entrées, appeler `resoudre`, écrire les sorties et `metrics.json`.
5. Lancer seul : `python -m modules.m4_personnel.optimizer` puis la chaîne : `python -m orchestrator.run_all reference`
6. Vérifier : `python tools/validate_contract.py reference` et `pytest`.
7. Pull Request en cochant ma ligne dans le tableau d'avancement du README ; dès que la CI est verte, je la fusionne moi-même (`gh pr merge --squash --delete-branch`). Conflit de fusion : demander l'aide du membre 9.
