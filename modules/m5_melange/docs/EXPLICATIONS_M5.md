# Explications simples du module M5 (pour l'oral)

Ce document explique le fonctionnement du module **M5 (Mélange des huiles)** en français simple, étape par étape, pour que tu puisses le présenter et répondre aux questions lors de la validation.

---

## 1. Le problème en une phrase (et un exemple chiffré)

Chaque semaine, nos huileries produisent 3 qualités d'huile d'olive :
- **Q1** : très bonne huile, très peu acide (**0,4 %** d'acidité),
- **Q2** : huile moyenne (**1,2 %** d'acidité),
- **Q3** : huile plus acide (**2,8 %** d'acidité).

Ces huiles sont envoyées à l'usine centrale (Sousse, `S04`) pour fabriquer 3 produits commerciaux :
- **EV (Extra Vierge)** : vendu le plus cher (**12 000 DT/t**), mais son acidité moyenne ne doit pas dépasser **0,8 %**.
- **V (Vierge)** : vendu **10 000 DT/t**, acidité max **2,0 %**.
- **VC (Vierge Courante)** : vendu **8 500 DT/t**, acidité max **3,3 %**.

**L'idée clé du mélange :** on a le droit de mélanger une huile très bonne (`Q1`, 0,4 %) avec une huile un peu plus acide (`Q2`, 1,2 %) tant que la moyenne reste $\le 0,8\,\%$ ! On augmente ainsi le volume d'Extra Vierge vendu à 12 000 DT/t.

### Exemple chiffré (le test à la main)
Imaginons qu'à l'usine ($\delta = 0$ km), on dispose cette semaine de :
- **10 tonnes** de `Q1` (à 0,4 %),
- **15 tonnes** de `Q2` (à 1,2 %).

Combien de tonnes de `Q2` peut-on glisser dans l'Extra Vierge (`EV`, max 0,8 %) avec les 10 t de `Q1` ?
- Chaque tonne de `Q1` (0,4 %) est **0,4 point en dessous** de la limite 0,8 %.
- Chaque tonne de `Q2` (1,2 %) est **0,4 point au-dessus** de la limite 0,8 %.
- Pour que la moyenne ne dépasse pas 0,8 %, on peut mettre au maximum **1 tonne de `Q2` pour 1 tonne de `Q1`** ($x_{Q2,EV} \le x_{Q1,EV}$).
- Donc avec 10 t de `Q1`, on ajoute **10 t de `Q2`** $\rightarrow$ **20 t d'Extra Vierge** à exactement $(10 \times 0,4 + 10 \times 1,2)/20 = 0,8\,\%$.
- Il reste $15 - 10 = \mathbf{5\text{ t}}$ de `Q2` (acidité 1,2 % $\le$ 2,0 %), qu'on vend en **Vierge (V)**.
- Recette totale : $20 \times 12\,000 + 5 \times 10\,000 = 240\,000 + 50\,000 = \mathbf{290\,000\text{ DT}}$.

---

## 2. Les briques du modèle mathématique

### Ensembles
- $S$ : les huileries actives (celles présentes dans `production.csv`, par ex. 4 sites).
- $Q$ : les qualités d'huile (`Q1`, `Q2`, `Q3`).
- $P$ : les produits finis (`EV`, `V`, `VC`).
- $T$ : les semaines (1 à 6).

### Paramètres (tous lus depuis les fichiers, jamais écrits en dur)
- $H_{s,q,t}$ : tonnes d'huile de qualité $q$ produites au site $s$ la semaine $t$ (`production.csv`).
- $a_q$ : acidité en % de la qualité $q$ (`qualites.csv`).
- $A_p$ : acidité maximale autorisée en % pour le produit $p$ (`produits.csv`).
- $\pi_p$ : prix de vente vrac en DT/t du produit $p$ (`produits.csv`).
- $\delta_s$ : distance routière en km du site $s$ à l'usine (`sites_candidats.csv` + `distance_km`). Vaut $0$ si $s$ est l'usine.
- $c$ : coût de transport d'une tonne d'huile par km (`cout_tkm_huile` dans `parametres.json`).

### Variable de décision
- $x_{s,q,p,t} \ge 0$ : nombre de **tonnes** d'huile de qualité $q$ provenant du site $s$ incorporées dans le produit $p$ pendant la semaine $t$.
- C'est une variable **continue** (on peut mélanger 10,5 tonnes, il n'y a aucun « oui/non » ni entier). M5 est donc un **PL** (Programme Linéaire), très rapide à résoudre.

### Fonction objectif (à maximiser)
$$\max \sum_{s,q,p,t} (\pi_p - c \cdot \delta_s) \, x_{s,q,p,t}$$
Pour chaque tonne mélangée, on gagne le prix du produit $\pi_p$, mais on paie le transport $c \cdot \delta_s$ pour amener l'huile depuis l'huilerie $s$ jusqu'à l'usine.

### Contraintes
1. **Disponibilité (contrainte 1)** — Pour chaque site $s$, qualité $q$ et semaine $t$ :
   $$\sum_{p \in P} x_{s,q,p,t} \le H_{s,q,t}$$
   *Explication simple :* on ne peut pas utiliser plus d'huile que ce que l'huilerie a produit cette semaine-là.

2. **Acidité maximale (contrainte 2)** — Pour chaque produit $p$ et chaque semaine $t$ :
   $$\sum_{s,q} a_q \, x_{s,q,p,t} \le A_p \sum_{s,q} x_{s,q,p,t}$$
   qui s'écrit aussi $\sum_{s,q} (a_q - A_p)\, x_{s,q,p,t} \le 0$.

---

## 3. Pourquoi la contrainte d'acidité est-elle linéaire ? Et pourquoi par produit ET par semaine ?

- **Pourquoi elle est linéaire :** l'acidité moyenne d'un mélange est une moyenne pondérée $\frac{\sum a_q \, x}{\sum x}$. Si on l'écrivait telle quelle ($\frac{\sum a_q x}{\sum x} \le A_p$), on diviserait par une somme de variables, ce qui est **non linéaire** (Gurobi n'aime pas et ce n'est plus un PL) et pose problème si $\sum x = 0$ (division par zéro). En multipliant les deux côtés par $\sum x \ge 0$, on obtient $\sum a_q x \le A_p \sum x$, qui est **100 % linéaire** et reste vraie même si $\sum x = 0$ ($0 \le 0$) !
- **Pourquoi par produit ET par semaine :** chaque produit a sa propre norme ($0,8\,\%$, $2,0\,\%$, $3,3\,\%$), et les lots produits chaque semaine doivent respecter la norme **chaque semaine** (on ne peut pas vendre un produit trop acide en semaine 1 en espérant compenser en semaine 6).

---

## 4. Ce que fait chaque fonction de `optimizer.py`

1. `charger_donnees()` : lit `qualites.csv`, `produits.csv`, `sites_candidats.csv` et `production.csv` (sortie réelle de M3 ou mock). Elle transforme les 3 colonnes `huile_Q1_t`, `huile_Q2_t`, `huile_Q3_t` en lignes grâce à `pandas.melt` et calcule les distances routières $\delta_s$ jusqu'à l'usine via `distance_km`. Si un fichier manque ou est vide, elle renvoie proprement un message d'erreur sans planter.
2. `construire_modele()` : crée le modèle Gurobi `M5_Melange`, applique `OutputFlag`, `TimeLimit`, `MIPGap`, déclare les variables continues $x_{s,q,p,t} \ge 0$, pose l'objectif et les contraintes (1) et (2).
3. `resoudre()` : lance `m.optimize()`, vérifie le statut (`optimal`, `faisable` ou `infaisable`), extrait les tableaux `melange.csv` (en filtrant les valeurs $\le \text{TOL} = 10^{-6}$) et `produits_finis.csv` (avec une ligne pour chaque couple `(produit, semaine)`, mettant `0.0` pour l'acidité si le volume est nul), et calcule les indicateurs de `metrics.json`.
4. `ecrire_sorties()` : écrit `melange.csv` et `produits_finis.csv` via `common.io.write_output()` qui contrôle l'ordre exact des colonnes.
5. `ecrire_metrics()` : point unique d'écriture de `metrics.json` au format standard B5.
6. `run()` : chef d'orchestre du module. Accepte la signature du groupe `run(scenario, params)` et la signature B4 `run(data_dir, inputs_dir, out_dir, params)`. Garantit que même en cas de problème (fichier absent, vide, modèle infaisable), des CSV à en-têtes et un `metrics.json` avec `statut = "infaisable"` sont écrits.

---

## 5. 8 questions probables d'un correcteur (et comment répondre)

1. **Pourquoi M5 est-il un PL et pas un PLNE ?**
   Parce que toutes les variables $x_{s,q,p,t}$ représentent des tonnes d'huile (quantités continues divisibles), sans variable binaire ni entière. Cela rend la résolution quasi instantanée (< 0,3 s).

2. **Comment garantissez-vous que la contrainte d'acidité reste linéaire et sans division par zéro ?**
   En multipliant $\frac{\sum a_q x}{\sum x} \le A_p$ par $\sum x \ge 0$, ce qui donne $\sum (a_q - A_p) x \le 0$. Même si un produit a un volume nul ($\sum x = 0$), l'inégalité devient $0 \le 0$ sans erreur.

3. **Combien de variables et de contraintes avez-vous sur le cas de référence (4 sites, 6 semaines) ?**
   $|S|\cdot|Q|\cdot|P|\cdot|T| = 4 \times 3 \times 3 \times 6 = 216$ variables, et $|S|\cdot|Q|\cdot|T| + |P|\cdot|T| = 72 + 18 = 90$ contraintes.

4. **Pourquoi obtient-on environ 83,3 % d'Extra Vierge dans le cas 55 % Q1 / 30 % Q2 / 15 % Q3 ?**
   L'acidité moyenne de la récolte est $0,55 \times 0,4 + 0,30 \times 1,2 + 0,15 \times 2,8 = 1,0\,\%$. En mélangeant toute l'huile en EV (0,8 %) et V (2,0 %), la part $\alpha$ d'EV vérifie $0,8\alpha + 2,0(1-\alpha) = 1,0 \implies 1,2\alpha = 1,0 \implies \alpha = 5/6 \approx 83,33\,\%$. Le reste (16,67 %) va en V, et VC vaut 0.

5. **Pourquoi le terme de transport $-c \cdot \delta_s$ ne réduit-il pas la part d'Extra Vierge ?**
   Parce que pour chaque huilerie, $\pi_p > c \cdot \delta_s$ même pour le site le plus éloigné : il est toujours rentable de transformer 100 % de l'huile produite. Comme toute l'huile est utilisée, le coût total de transport $\sum_s c \cdot \delta_s H_s$ est une constante, et l'optimiseur maximise la valeur des produits finis.

6. **Que se passe-t-il dans le scénario S7 où l'acidité max de l'EV passe de 0,8 % à 0,6 % ?**
   La contrainte sur l'EV devient plus stricte : chaque tonne de Q1 (0,4 %) n'offre plus que $0,2$ point de marge au lieu de $0,4$. On peut donc incorporer beaucoup moins de Q2 et Q3 dans l'EV, le volume d'EV baisse fortement et une plus grande part bascule vers V (ou VC). Comme rien n'est codé en dur, il suffit de modifier `produits.csv` pour que le modèle s'adapte.

7. **Pourquoi ne créez-vous pas de variables pour les 8 sites candidats ?**
   On ne crée des variables que pour les sites effectivement ouverts qui apparaissent dans `production.csv` (les huileries fermées n'ont pas d'huile à mélanger). Cela évite des variables inutiles et respecte le dimensionnement attendu (216 variables pour 4 sites ouverts).

8. **Quelle est la principale limite de ce modèle dans la réalité ?**
   Selon les normes oléicoles (COI), l'acidité libre ne suffit pas à classer une huile en « Extra Vierge » : il faut aussi contrôler l'indice de peroxydes, les polyphénols et passer une dégustation (absence de défaut sensoriel). De plus, le modèle suppose un mélange instantané chaque semaine sans cuves tampons inter-semaines.
