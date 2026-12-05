# M9 – Tournées de livraison (PLNE)

**Responsable : Membre 9** · Tâche commune : 9 — README, aide aux conflits de fusion, graphiques Plotly

> Fiche recopiée de la partie E du PDF (`docs/ZitFlow_Document_Detaille.pdf`). En cas de doute, le PDF fait foi.
> Signature imposée : `run(scenario="reference", params=None) -> dict` (remplace celle de la partie B4).

## Mes deadlines

| Livrable | Deadline |
| -------- | -------- |
| Cloner + installer + lire les parties A à D et sa fiche | sam 5, 23h |
| Test à la main de son module réussi | dim 6, 23h |
| Sa partie du rapport (modèle + limites) + son bloc du compte rendu (photo, nom, contribution) | mar 8, 23h |
| Aide à la résolution des conflits de fusion | en continu |
| Module terminé | mar 8, 12h |
| README final + graphiques | mar 8, 23h |

## Mission

Pour chaque semaine, organiser les tournées des 3 camions qui livrent les 12 clients tunisiens depuis l'usine de Sousse, en respectant la capacité des camions et les horaires des clients.

## Entrées

- ventes.csv (marché TN, M7)
- data/clients.csv
- data/parametres.json

## Modèle mathématique

**Ensembles** : V = {dépôt} ∪ C (12 clients), K camions (3). Le modèle est résolu une fois par semaine.

**Paramètres** : q_c = ventes TN de la semaine × part du client ; d_ij km ; t_ij = d_ij/60 × 60 minutes (`vitesse_kmh`) ; [e_c, l_c] fenêtre (minutes depuis 6h) ; s = 30 min (`service_min`) ; Q = 10 t (`cap_camion_t`) ; L = 720 min (`journee_min`) ; c = 1,2 DT/km (`cout_km_camion`) ; M = 2 000 (`big_m`).

**Variables** : x_ijk ∈ {0,1} le camion k va de i à j ; y_ck ∈ {0,1} le client c est servi par k ; T_ik ≥ 0 heure d'arrivée (minutes depuis 6h).

**Fonction objectif** : `Min Σ c·d_ij·x_ijk`

**Contraintes** :

- (1) Σ_k y_ck = 1 (chaque client est servi une fois).
- (2) Σ_i x_ick = y_ck et Σ_j x_cjk = y_ck (on entre et on sort d'un client servi).
- (3) Chaque camion part au plus une fois du dépôt et y revient.
- (4) Σ_c q_c·y_ck ≤ Q (capacité).
- (5) T_jk ≥ T_ik + s + t_ij − M·(1 − x_ijk) (temps, et élimination des sous-tours).
- (6) e_c ≤ T_ck ≤ l_c si y_ck = 1 (fenêtres de temps) ; retour au dépôt avant L.

## Sortie

tournees.csv, metrics.json (km, coût, nombre de camions). Dans tournees.csv, « de » et « vers » valent un id_client ou l'usine (S04).

### Convention du groupe (contrat, `common/contract.py` → CONVENTIONS)

- **`charge_t` = quantité LIVRÉE au client « vers »** (t) ; 0 sur le dernier trajet de retour au dépôt.

Colonnes exactes : voir `common/contract.py` (CONTRACT). Fichiers écrits dans `outputs/<scenario>/m9_tournees/`.

## Page de l'application

Carte des tournées (une couleur par camion), tableau des arrivées avec la fenêtre de chaque client. → `app/pages/9_M9_Tournees.py`

## Test à la main

3 clients sur une ligne droite à 10, 20 et 30 km du dépôt, 2 t chacun, 1 camion. Attendu : une seule tournée 0 → 10 → 20 → 30 → 0, soit 60 km et 72 DT.

Écrit en pytest dans `modules/m9_tournees/tests/test_m9.py` (marqué `skip` : retirer le `skip` quand le modèle marche).

## Résultat de référence

Semaine 1 : 25 t, 3 camions, coût ≈ 1 123 DT, résolu en moins d'une seconde. Taille : 543 variables, 636 contraintes.

## Pièges à éviter

Oublier le temps de service ; M trop petit ; mettre le dépôt dans la contrainte de temps entrante.

## Extension (si le temps le permet)

Coût fixe par camion utilisé ; deuxième dépôt (Sfax).

## Ressources

VRP : livre de Pedroso et Kubo, chapitre « Vehicle routing problem ».

## Comment travailler

1. Écrire le modèle sur papier à partir de cette fiche.
2. Coder `resoudre(donnees, params)` dans `optimizer.py`, avec :
   `donnees = {"clients": DataFrame (colonnes de clients.csv), "demande_t": ventes TN de la semaine (t), "distances": {(i, j): km} avec i, j ∈ {usine} ∪ clients, "semaine": int}`
3. Faire passer le test à la main : `pytest modules/m9_tournees`
4. Coder `run()` : lire les entrées, appeler `resoudre`, écrire les sorties et `metrics.json`.
5. Lancer seul : `python -m modules.m9_tournees.optimizer` puis la chaîne : `python -m orchestrator.run_all reference`
6. Vérifier : `python tools/validate_contract.py reference` et `pytest`.
7. Pull Request en cochant ma ligne dans le tableau d'avancement du README ; dès que la CI est verte, je la fusionne moi-même (`gh pr merge --squash --delete-branch`). Conflit de fusion : demander l'aide du membre 9.
