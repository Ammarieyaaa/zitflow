# M6 – Conditionnement (PLM)

Module de la chaîne ZitFlow qui décide, chaque semaine, comment l'huile produite par M5 est conditionnée dans l'usine de Sousse.

## 1. Problème traité

Chaque semaine, M6 décide :
- quelle quantité de chaque huile (extra vierge EV, vierge V, vierge courante VC) est mise en **bouteilles (BT)**, en **bidons (BD)** ou laissée en **vrac (VR)** ;
- sur quel format chacune des deux lignes (LC1, LC2) est réglée.

**Objectif :** satisfaire au mieux les objectifs en bouteilles et en bidons, au moindre coût.

## 2. Modèle mathématique

Programme linéaire en nombres mixtes (PLM) : des variables continues (tonnes) et binaires (réglage des lignes).

**Ensembles :** P produits, F formats (BT, BD, VR), L lignes (LC1, LC2), T = 6 semaines.

| Paramètre | Signification | Valeur |
|---|---|---|
| V_pt | Volume du produit p la semaine t (issu de M5) | `produits_finis.csv` |
| e_f | Coût d'emballage du format f (DT/t) | BT 1 320 · BD 660 · VR 30 |
| C_l | Capacité de la ligne l (t/semaine) | LC1 120 · LC2 150 |
| D_f | Objectif du format f (t/semaine) | BT 160 · BD 25 |
| G | Coût de réglage d'une ligne sur un format (DT) | 1 500 |
| μ | Pénalité par tonne d'objectif manqué (DT/t) | 3 000 |

LC1 sait faire BT et BD, LC2 sait faire BD uniquement.

**Variables de décision**

| Variable | Domaine | Signification |
|---|---|---|
| b_pft | réelle ≥ 0 | Tonnes du produit p conditionnées au format f la semaine t |
| z_lft | binaire | 1 si la ligne l est réglée sur le format f la semaine t |
| m_ft | réelle ≥ 0 | Tonnes manquantes par rapport à l'objectif D_f |

**Fonction objectif :**

`Min  Σ e_f·b_pft  +  G·Σ z_lft  +  μ·Σ m_ft`

(coût d'emballage + coût de réglage + pénalité de manque)

**Contraintes**

| N° | Expression | Sens métier |
|---|---|---|
| (1) | Σ_f b_pft = V_pt | Tout le produit disponible est conditionné |
| (2) | Σ_p b_pft ≤ Σ_l C_l·z_lft (f = BT, BD) | Une ligne non réglée ne produit rien, et on respecte sa capacité |
| (3) | Σ_p b_pft + m_ft ≥ D_f (f = BT, BD) | Le volume du format plus le manque atteint l'objectif |
| (4) | Σ_f z_lft ≤ 1 | Un seul format par ligne et par semaine |
| (5) | b_VC,BT,t = b_VC,BD,t = 0 | La vierge courante part toujours en vrac |

## 3. Entrées et sorties

**Entrées :** `produits_finis.csv` (M5), `data/formats.csv`, `data/lignes_conditionnement.csv`, `data/marches.csv`, `data/parametres.json`.

**Sorties** (dans `outputs/<scenario>/m6_conditionnement/`) :
- `conditionnement.csv` : produit, format, semaine, volume
- `lignes_format.csv` : ligne, semaine, format
- `metrics.json` : statut, coût total, temps de résolution, taille du modèle, indicateurs

## 4. Résultats du scénario de référence

| Indicateur | Valeur |
|---|---|
| Statut | optimal |
| Coût total | 1 852 902 DT |
| Taille du modèle | 66 variables (36 b, 18 z, 12 m), 48 contraintes |
| Temps de résolution | 0,02 s |
| Bouteilles manquantes | 240 t sur 6 semaines (40 t/semaine) |
| Bidons manquants | 0 t |
| Réglages de lignes | 12 (identiques chaque semaine) |

**Répartition du coût**

| Poste | Coût |
|---|---|
| Emballage | ≈ 1 114 902 DT |
| Réglages (12 × 1 500 DT) | 18 000 DT |
| Pénalités de manque (240 t × 3 000 DT) | 720 000 DT |

**Décisions du modèle, identiques chaque semaine :**
- LC1 réglée sur les bouteilles : 120 t, sa capacité maximale ;
- LC2 réglée sur les bidons : 25 t, exactement la demande ;
- tout le reste de l'huile part en vrac.

## 5. Interprétation

Le résultat principal est un **goulot d'étranglement sur les bouteilles**. Le manque ne vient pas d'un manque d'huile (la plus grande partie part en vrac), mais de la capacité : seule LC1 sait faire des bouteilles, avec 120 t/semaine pour 160 t demandées. Ce manque représente 720 000 DT de pénalités, soit environ 39 % du coût total.

Le modèle remplit LC1 au maximum parce qu'une tonne de bouteilles coûte 1 290 DT de plus qu'une tonne de vrac, alors qu'une tonne manquante coûte 3 000 DT. Si la pénalité descendait sous 1 290 DT/t, il serait moins cher de ne plus fabriquer de bouteilles et de payer le manque.

**Décision utile pour l'entreprise :** augmenter la capacité d'embouteillage (scénario S8, LC1 portée à 200 t/semaine, ou une deuxième ligne à bouteilles).

## 6. Limites

- **Tout est supposé connu à l'avance :** volumes de M5, demandes et capacités. Le modèle ne prévoit ni panne, ni temps d'arrêt lors d'un changement de format.
- **Pas de stock :** chaque semaine est traitée séparément, l'huile doit être conditionnée la même semaine.
- **Pénalité μ = 3 000 DT/t fixée par hypothèse**, pas mesurée sur des données réelles, alors qu'elle influence fortement le résultat.
- **Le coût d'emballage ne dépend pas du produit :** le modèle ne distingue pas l'EV de la V.

## 7. Perspectives

- Augmenter la capacité des bouteilles : agrandir LC1 (scénario S8) ou permettre à LC2, presque vide (25 t sur 150 t), de faire des bouteilles.
- Ajouter des stocks entre les semaines pour produire en avance quand une ligne est libre.
- Tester des cas incertains (demande plus forte, panne d'une ligne) pour vérifier la robustesse du planning.

## 8. Lancer le module

```
python -m modules.m6_conditionnement.optimizer      # M6 seul
python -m orchestrator.run_all reference            # toute la chaîne
pytest modules/m6_conditionnement                   # tests
streamlit run app/app.py                            # application, page M6
```

Page de l'application : `app/pages/6_M6_Conditionnement.py`
