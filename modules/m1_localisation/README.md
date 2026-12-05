# M1 – Localisation des huileries (PLNE)

**Responsable : Membre 1** · Tâche commune : 1 — Structure Streamlit + page Import

> Fiche recopiée de la partie E du PDF (`docs/ZitFlow_Document_Detaille.pdf`). En cas de doute, le PDF fait foi.
> Signature imposée : `run(scenario="reference", params=None) -> dict` (remplace celle de la partie B4).

## Mes deadlines

| Livrable | Deadline |
| -------- | -------- |
| Cloner + installer + lire les parties A à D et sa fiche | sam 5, 23h |
| Test à la main de son module réussi | dim 6, 23h |
| Sa partie du rapport (modèle + limites) + son bloc du compte rendu (photo, nom, contribution) | mar 8, 23h |
| Structure Streamlit + modèle de page | dim 6, 23h |
| Module terminé (sortie + page) | lun 7, 14h |
| Page Import | lun 7, 23h |

## Mission

Choisir les huileries à ouvrir parmi les 8 sites candidats et rattacher chaque zone de production à une huilerie ouverte, au coût minimum, dans la limite du budget.

## Entrées

- data/zones.csv (apport_t, lat, lon)
- data/sites_candidats.csv
- data/parametres.json

## Modèle mathématique

**Ensembles** : Z = zones (12), S = sites candidats (8).

**Paramètres** : q_z apport de la zone (t) ; d_zs distance (km) ; f_s coût fixe (DT) ; Cap_s capacité (t/jour) ; H = 42 jours (`jours_saison`) ; c = 0,12 DT/t·km (`cout_tkm_olives`) ; B = 800 000 DT (`budget_ouverture_dt`) ; Dmax = 250 km (`distance_max_km`).

**Variables** : y_s ∈ {0,1} = 1 si le site s est ouvert ; a_zs ∈ {0,1} = 1 si la zone z est rattachée au site s.

**Fonction objectif** : `Min Σ_s f_s·y_s + Σ_z Σ_s c·q_z·d_zs·a_zs`

**Contraintes** :

- (1) Σ_s a_zs = 1 pour chaque zone z (chaque zone a exactement une huilerie).
- (2) a_zs ≤ y_s (on ne rattache une zone qu'à une huilerie ouverte).
- (3) Σ_z q_z·a_zs ≤ H·Cap_s·y_s (capacité sur les 42 jours).
- (4) Σ_s f_s·y_s ≤ B (budget).
- (5) a_zs = 0 si d_zs > Dmax (zones trop éloignées).

## Sortie

huileries_ouvertes.csv, affectation_zones.csv, metrics.json (indicateurs : nombre d'huileries, coût fixe, coût de transport).

Colonnes exactes : voir `common/contract.py` (CONTRACT). Fichiers écrits dans `outputs/<scenario>/m1_localisation/`.

## Page de l'application

Curseur « budget », carte des sites (vert = ouvert, gris = fermé), lignes zone → huilerie, tableau des coûts. → `app/pages/1_M1_Localisation.py`

## Test à la main

2 zones (A et B, 100 t chacune), 2 sites (S1 et S2), c = 1 DT/t·km. Distances : A-S1 10, A-S2 50, B-S1 60, B-S2 10. Si f1 = f2 = 1 000 DT : les deux sites ouvrent, coût 4 000. Si f1 = f2 = 5 000 DT : seul S2 ouvre, coût 11 000 (S1 seul coûterait 12 000).

Écrit en pytest dans `modules/m1_localisation/tests/test_m1.py` (marqué `skip` : retirer le `skip` quand le modèle marche).

## Résultat de référence

Ouvre Sfax, Sidi Bouzid, Kairouan et Nabeul ; coût ≈ 809 600 DT (740 000 de coûts fixes). Taille : 104 variables, 142 contraintes.

## Pièges à éviter

Oublier y_s dans la contrainte de capacité ; calculer les distances avec des degrés au lieu de radians (utiliser `common.io.distance_km`).

## Extension (si le temps le permet)

Agrandir un site (option « grande capacité » avec un coût fixe plus élevé).

## Ressources

Exemple « facility » de Gurobi (docs.gurobi.com) ; dépôt Gurobi modeling-examples, « Facility Location ».

## Comment travailler

1. Écrire le modèle sur papier à partir de cette fiche.
2. Coder `resoudre(donnees, params)` dans `optimizer.py`, avec :
   `donnees = {"zones": DataFrame (colonnes de zones.csv), "sites": DataFrame (colonnes de sites_candidats.csv), "distances": {(id_zone, id_site): km}}`
3. Faire passer le test à la main : `pytest modules/m1_localisation`
4. Coder `run()` : lire les entrées, appeler `resoudre`, écrire les sorties et `metrics.json`.
5. Lancer seul : `python -m modules.m1_localisation.optimizer` puis la chaîne : `python -m orchestrator.run_all reference`
6. Vérifier : `python tools/validate_contract.py reference` et `pytest`.
7. Pull Request en cochant ma ligne dans le tableau d'avancement du README ; dès que la CI est verte, je la fusionne moi-même (`gh pr merge --squash --delete-branch`). Conflit de fusion : demander l'aide du membre 9.
