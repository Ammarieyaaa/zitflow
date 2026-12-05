# M8 – Ports et chemins d'export (PLNE)

**Responsable : Membre 8** · Tâche commune : 8 — Carte Folium

> Fiche recopiée de la partie E du PDF (`docs/ZitFlow_Document_Detaille.pdf`). En cas de doute, le PDF fait foi.
> Signature imposée : `run(scenario="reference", params=None) -> dict` (remplace celle de la partie B4).

## Mes deadlines

| Livrable | Deadline |
| -------- | -------- |
| Cloner + installer + lire les parties A à D et sa fiche | sam 5, 23h |
| Test à la main de son module réussi | dim 6, 23h |
| Sa partie du rapport (modèle + limites) + son bloc du compte rendu (photo, nom, contribution) | mar 8, 23h |
| Carte Folium (avec les mocks) | lun 7, 23h |
| Module terminé | mar 8, 12h |

## Mission

Pour chaque marché étranger et chaque semaine, choisir le port d'export et le chemin routier depuis l'usine de Sousse, au coût minimum, sans dépasser la capacité des ports.

## Entrées

- ventes.csv (M7)
- data/noeuds.csv
- data/arcs_routiers.csv
- data/ports.csv
- data/fret.csv
- data/parametres.json

## Modèle mathématique

**Ensembles** : N nœuds (15), A arcs (dans les deux sens), K marchés export (IT, ES, FR, US, CN), Pt ports, T semaines.

**Paramètres** : V_kt volume exporté ; d_ij km ; c = 0,15 DT/t·km (`cout_tkm_huile`) ; φ_p frais de port ; ψ_pk fret ; Cap_p capacité (t/semaine) ; o = Sousse (usine, nœud N01). Le nœud de chaque port est la colonne id_noeud de ports.csv.

**Variables** : x_ijkt ∈ {0,1} l'arc (i,j) est utilisé pour le marché k ; y_kpt ∈ {0,1} le port p est choisi pour k.

**Fonction objectif** : `Min Σ c·d_ij·V_kt·x_ijkt + Σ (φ_p + ψ_pk)·V_kt·y_kpt`

**Contraintes** :

- (1) Σ_p y_kpt = 1 (un port par marché et par semaine).
- (2) Conservation du flux : pour chaque nœud n, (arcs sortants − arcs entrants) = 1 si n = o, − y_kpt si n est le nœud du port p, 0 sinon.
- (3) Σ_k V_kt·y_kpt ≤ Cap_p (capacité des ports).

## Sortie

routes_export.csv, metrics.json.

Colonnes exactes : voir `common/contract.py` (CONTRACT). Fichiers écrits dans `outputs/<scenario>/m8_ports/`.

## Page de l'application

Carte : chemin vers chaque port, épaisseur selon le volume ; tableau coût par marché. → `app/pages/8_M8_Ports.py`

## Test à la main

Sans limite de capacité, coût par tonne vers l'Italie : Sfax 160,5 km → 0,15 × 160,5 + 25 + 70 = 119,08 ; Sousse 0 km → 30 + 75 = 105,00 ; Radès 167,2 km → 0,15 × 167,2 + 20 + 60 = 105,08. Attendu : Sousse (de très peu).

Écrit en pytest dans `modules/m8_ports/tests/test_m8.py` (marqué `skip` : retirer le `skip` quand le modèle marche).

## Résultat de référence

Avec les capacités : Italie, France, États-Unis et Chine par Radès, Espagne par Sousse (Radès est plein). Taille : ≈ 1 290 variables, 498 contraintes (le plus gros module, encore sous la limite de 2 000).

## Pièges à éviter

Oublier les arcs dans les deux sens ; créer des cycles (la conservation du flux les évite).

## Extension (si le temps le permet)

Plusieurs usines de départ ; coût de stockage au port.

## Ressources

Plus court chemin (cours) ; livre de Pedroso et Kubo, chapitre graphes.

## Comment travailler

1. Écrire le modèle sur papier à partir de cette fiche.
2. Coder `resoudre(donnees, params)` dans `optimizer.py`, avec :
   `donnees = {"ventes": DataFrame (colonnes de ventes.csv), "noeuds": DataFrame, "arcs": DataFrame (arcs_routiers.csv), "ports": DataFrame, "fret": DataFrame}`
3. Faire passer le test à la main : `pytest modules/m8_ports`
4. Coder `run()` : lire les entrées, appeler `resoudre`, écrire les sorties et `metrics.json`.
5. Lancer seul : `python -m modules.m8_ports.optimizer` puis la chaîne : `python -m orchestrator.run_all reference`
6. Vérifier : `python tools/validate_contract.py reference` et `pytest`.
7. Pull Request en cochant ma ligne dans le tableau d'avancement du README ; dès que la CI est verte, je la fusionne moi-même (`gh pr merge --squash --delete-branch`). Conflit de fusion : demander l'aide du membre 9.
