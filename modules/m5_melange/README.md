# M5 – Mélange des huiles (PL)

**Responsable : Membre 5 (May)** · Tâche commune : Moteur de scénarios

## But du module

Déterminer, pour chaque semaine de la campagne, quelle quantité de chaque qualité d'huile (`Q1`, `Q2`, `Q3`) provenant de chaque huilerie active doit être incorporée dans chaque produit fini (`EV` extra vierge, `V` vierge, `VC` vierge courante) à l'usine de mélange, afin de **maximiser la valeur nette** (recette vrac moins coût de transport de l'huile vers l'usine) tout en respectant **l'acidité maximale autorisée** de chaque produit.

M5 est un **programme linéaire (PL)** pur : toutes ses variables sont continues ($\ge 0$).

## Entrées

| Donnée | Fichier | Colonnes utilisées |
| --- | --- | --- |
| Huile produite par site et semaine | `outputs/<scenario>/m3_production/production.csv` (sinon `mocks/m3_production/production.csv`) | `id_site`, `semaine`, `huile_Q1_t`, `huile_Q2_t`, `huile_Q3_t` (transformées par `pandas.melt`) |
| Acidité de chaque qualité | `data/qualites.csv` | `id_qualite`, `acidite_pct` |
| Acidité max et prix vrac des produits | `data/produits.csv` | `id_produit`, `acidite_max_pct`, `prix_vrac_dt_t` |
| Coordonnées des sites et de l'usine | `data/sites_candidats.csv` | `id_site`, `lat`, `lon` |
| Paramètres globaux et Gurobi | `data/parametres.json` | `cout_tkm_huile`, `usine`, `facteur_detour`, `gurobi_time_limit`, `gurobi_mip_gap` |

Les distances routières $\delta_s$ entre chaque huilerie active et l'usine (`params["usine"]`) sont calculées via `distance_km` importée depuis `data/utils.py` (réexport de `common/io.py`), avec $\delta_s = 0$ pour le site-usine.

## Sorties

Écrites dans `outputs/<scenario>/m5_melange/` (ou `out_dir` si spécifié) :

- `melange.csv` : `id_site, id_qualite, id_produit, semaine, quantite_t` (flux $> \text{TOL} = 10^{-6}$).
- `produits_finis.csv` : `id_produit, semaine, volume_t, acidite_pct` (tous les couples produit × semaine, avec `0.0` si volume nul).
- `metrics.json` : format B5 à 8 clés (`module`, `statut`, `objectif`, `temps_resolution_s`, `nb_variables`, `nb_contraintes`, `indicateurs`, `hypotheses`).
  `indicateurs` contient : `volume_EV_t`, `volume_V_t`, `volume_VC_t`, `part_EV_pct`, `valeur_brute_dt`, `cout_transport_huile_dt`.

## Modèle mathématique (résumé)

- **Ensembles** : $S$ sites présents dans `production.csv`, $Q$ qualités, $P$ produits, $T$ semaines.
- **Variables** : $x_{s,q,p,t} \ge 0$ (tonnes d'huile de qualité $q$ du site $s$ affectées au produit $p$ la semaine $t$).
- **Objectif** : $\max \sum_{s,q,p,t} (\pi_p - c \cdot \delta_s) \, x_{s,q,p,t}$.
- **Contrainte (1) — Disponibilité** : $\forall (s,q,t), \; \sum_{p} x_{s,q,p,t} \le H_{s,q,t}$.
- **Contrainte (2) — Acidité maximale (linéaire, par produit et par semaine)** :
  $$\forall (p,t), \; \sum_{s,q} (a_q - A_p) \, x_{s,q,p,t} \le 0$$

Pour 4 sites et 6 semaines : **216 variables** ($4 \times 3 \times 3 \times 6$) et **90 contraintes** ($4 \times 3 \times 6 + 3 \times 6$).

## Commandes

- **Lancer M5 seul** (depuis la racine du dépôt) :
  ```bash
  python -m modules.m5_melange.optimizer
  ```
- **Lancer les tests pytest de M5** :
  ```bash
  pytest modules/m5_melange/tests -q
  ```
- **Interface Python** :
  - Convention du groupe : `run(scenario="reference", params=None) -> dict`
  - Compatibilité B4 (PDF) : `run(data_dir, inputs_dir, out_dir, params=None) -> dict`

## Hypothèses et limites

- **Hypothèses** : toute l'huile produite par M3 une semaine $t$ est disponible la même semaine à l'usine de mélange ; le transport de l'huile vrac vers l'usine est proportionnel au tonnage et à la distance routière ($c \cdot \delta_s$) ; aucune valeur métier n'est codée en dur.
- **Limites** :
  - La classification réelle d'une huile d'olive (extra vierge, vierge, vierge courante) dépend aussi d'autres critères physico-chimiques (peroxydes, polyphénols) et d'une analyse organoleptique (absence de défauts de goût), et pas uniquement du taux d'acidité.
  - M5 ne modélise pas de stockage d'huile vrac entre deux semaines avant mélange (ce rôle est assuré en aval par M6 pour les produits finis).
  - Le transport entre huileries et usine est modélisé de façon continue sans contrainte de taille de camion-citerne.
