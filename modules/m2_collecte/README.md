# M2 – Collecte des olives (PL)

**Responsable : Membre 2** · Tâche commune : 2 — Données de référence + tableau des sources et hypothèses

> Fiche recopiée de la partie E du PDF (`docs/ZitFlow_Document_Detaille.pdf`). En cas de doute, le PDF fait foi.
> Signature imposée : `run(scenario="reference", params=None) -> dict` (remplace celle de la partie B4).

## Mes deadlines

| Livrable | Deadline |
| -------- | -------- |
| Cloner + installer + lire les parties A à D et sa fiche | sam 5, 23h |
| Test à la main de son module réussi | dim 6, 23h |
| Sa partie du rapport (modèle + limites) + son bloc du compte rendu (photo, nom, contribution) | mar 8, 23h |
| Vérifier données et mocks | sam 5, 23h |
| Module terminé | lun 7, 16h |
| Tableau sources et hypothèses | mar 8, 18h |

## Mission

Décider chaque semaine combien de tonnes d'olives envoyer de chaque zone vers chaque huilerie ouverte, au coût minimum. Une zone peut envoyer à plusieurs huileries.

## Entrées

- data/recolte.csv
- huileries_ouvertes.csv (M1)
- data/parametres.json

## Modèle mathématique

**Ensembles** : Z = zones, S+ = huileries ouvertes, T = semaines 1 à 6.

**Paramètres** : r_zt olives récoltées (t) ; d_zs (km) ; Cap_s (t/jour) ; c = 0,12 DT/t·km (`cout_tkm_olives`) ; π = 2 000 DT/t pénalité pour olive perdue (`penalite_olive_perdue_dt_t`).

**Variables** : f_zst ≥ 0 tonnes envoyées de z vers s la semaine t ; u_zt ≥ 0 olives non collectées (perdues).

**Fonction objectif** : `Min Σ c·d_zs·f_zst + Σ π·u_zt`

**Contraintes** :

- (1) Σ_s f_zst + u_zt = r_zt (toutes les olives sont collectées ou perdues).
- (2) Σ_z f_zst ≤ 7·Cap_s (capacité hebdomadaire de l'huilerie ; 7 = `jours_semaine`).
- (3) f_zst = 0 si d_zs > Dmax.

## Sortie

collecte.csv, olives_perdues.csv, metrics.json (tonnes perdues, coût de transport).

Colonnes exactes : voir `common/contract.py` (CONTRACT). Fichiers écrits dans `outputs/<scenario>/m2_collecte/`.

## Page de l'application

Graphique des tonnes reçues par huilerie et par semaine (barres empilées), flux sur la carte, tableau des pertes. → `app/pages/2_M2_Collecte.py`

## Test à la main

1 zone de 100 t, 2 huileries de capacité 60 t/semaine, distances 10 et 20 km, c = 0,12. Résultat attendu : 60 t vers la plus proche, 40 t vers l'autre, 0 perdue, coût 0,12 × (60×10 + 40×20) = 168 DT.

Écrit en pytest dans `modules/m2_collecte/tests/test_m2.py` (marqué `skip` : retirer le `skip` quand le modèle marche).

## Résultat de référence

Environ 338 t perdues (2,2 %), surtout aux semaines 3 et 4 (pic de récolte). Coût ≈ 739 700 DT, dont ≈ 676 000 de pénalités. Taille : 360 variables, 156 contraintes.

## Pièges à éviter

Utiliser les huileries fermées ; oublier que la capacité est en t/jour (multiplier par 7).

## Extension (si le temps le permet)

Capacité des camions par zone ; stock de réception d'une semaine.

## Ressources

Problème de transport (cours) ; Gurobi modeling-examples « Supply Network Design ».

## Comment travailler

1. Écrire le modèle sur papier à partir de cette fiche.
2. Coder `resoudre(donnees, params)` dans `optimizer.py`, avec :
   `donnees = {"recolte": DataFrame (colonnes de recolte.csv), "huileries": DataFrame (colonnes de huileries_ouvertes.csv), "distances": {(id_zone, id_site): km}}`
3. Faire passer le test à la main : `pytest modules/m2_collecte`
4. Coder `run()` : lire les entrées, appeler `resoudre`, écrire les sorties et `metrics.json`.
5. Lancer seul : `python -m modules.m2_collecte.optimizer` puis la chaîne : `python -m orchestrator.run_all reference`
6. Vérifier : `python tools/validate_contract.py reference` et `pytest`.
7. Pull Request en cochant ma ligne dans le tableau d'avancement du README ; dès que la CI est verte, je la fusionne moi-même (`gh pr merge --squash --delete-branch`). Conflit de fusion : demander l'aide du membre 9.
