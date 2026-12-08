# Modèle M5 — Mélange des huiles (Brouillon de section de rapport)

## 1. Description du problème

Le module **M5 (Mélange des huiles)** assure la jonction entre l'amont (trituration des olives dans les huileries, M3) et l'aval (conditionnement et commercialisation, M6–M9). Chaque semaine de la campagne, les huileries ouvertes produisent trois qualités d'huile en vrac (`Q1`, `Q2`, `Q3`) caractérisées par des taux d'acidité croissants (`qualites.csv`). Cette huile est acheminée vers l'usine centrale de mélange et de conditionnement (`S04`, Sousse) afin d'être assemblée en trois produits finis (`EV` : extra vierge, `V` : vierge, `VC` : vierge courante), soumis chacun à une limite réglementaire d'acidité maximale (`produits.csv`).

L'objectif de M5 est de déterminer, semaine par semaine, l'affectation optimale des lots d'huile par site et par qualité vers chaque produit fini afin de **maximiser la valeur nette totale** (chiffre d'affaires potentiel en vrac diminué du coût de transport de l'huile des huileries vers l'usine).

---

## 2. Formulation mathématique (PL)

### Ensembles
- $S$ : ensemble des huileries actives présentes dans `production.csv` ($|S| = 4$ dans le cas de référence).
- $Q$ : ensemble des qualités d'huile (`Q1`, `Q2`, `Q3`).
- $P$ : ensemble des produits finis (`EV`, `V`, `VC`).
- $T$ : ensemble des semaines de l'horizon ($T = \{1, \dots, 6\}$).

### Paramètres
- $H_{s,q,t} \ge 0$ : quantité d'huile de qualité $q$ produite par l'huilerie $s$ la semaine $t$ (tonnes, issue de M3).
- $a_q$ : acidité de la qualité $q$ (%).
- $A_p$ : acidité maximale autorisée pour le produit $p$ (%).
- $\pi_p$ : prix de valorisation en vrac du produit $p$ (DT/t).
- $\delta_s$ : distance routière entre l'huilerie $s$ et l'usine (km, calculée par haversine $\times$ facteur de détour ; $\delta_s = 0$ si $s$ est l'usine).
- $c$ : coût unitaire de transport de l'huile en vrac (DT/t·km).

### Variables de décision
$$x_{s,q,p,t} \ge 0 \quad \forall s \in S, \; q \in Q, \; p \in P, \; t \in T$$
Quantité (en tonnes, continue) d'huile de qualité $q$ provenant du site $s$ et incorporée dans le produit $p$ durant la semaine $t$. Le modèle ne comporte aucune variable entière : il s'agit d'un programme linéaire (PL).

### Fonction objectif
$$\max \; Z = \sum_{s \in S} \sum_{q \in Q} \sum_{p \in P} \sum_{t \in T} (\pi_p - c \cdot \delta_s) \, x_{s,q,p,t}$$
Cette fonction maximise la différence entre la valeur brute des produits finis obtenus et le coût d'acheminement de l'huile vrac des huileries vers l'usine.

### Contraintes
1. **Conservation / disponibilité de l'huile** : pour chaque huilerie, qualité et semaine, la quantité totale incorporée dans les produits ne peut excéder la production disponible :
   $$\sum_{p \in P} x_{s,q,p,t} \le H_{s,q,t} \qquad \forall s \in S, \; q \in Q, \; t \in T$$
2. **Respect de l'acidité maximale (forme linéarisée)** : pour chaque produit et chaque semaine, la moyenne pondérée des acidités des huiles mélangées doit rester inférieure ou égale à $A_p$. En multipliant des deux côtés par le volume total du produit $\sum_{s,q} x_{s,q,p,t}$, la contrainte devient linéaire (et reste valide même à volume nul) :
   $$\sum_{s \in S} \sum_{q \in Q} (a_q - A_p) \, x_{s,q,p,t} \le 0 \qquad \forall p \in P, \; t \in T$$

Sur le cas à 4 sites et 6 semaines, le modèle compte exactement $|S|\cdot|Q|\cdot|P|\cdot|T| = 216$ variables et $|S|\cdot|Q|\cdot|T| + |P|\cdot|T| = 72 + 18 = 90$ contraintes.

---

## 3. Validation : test à la main et résultats sur jeu simulé

**Test à la main :** sur une seule semaine et au site-usine ($\delta = 0$), avec $10\text{ t}$ de `Q1` ($0,4\,\%$) et $15\text{ t}$ de `Q2` ($1,2\,\%$), la contrainte d'acidité de `EV` ($A_{\text{EV}} = 0,8\,\%$) s'écrit $(0,4 - 0,8)x_{Q1,\text{EV}} + (1,2 - 0,8)x_{Q2,\text{EV}} \le 0$, soit $x_{Q2,\text{EV}} \le x_{Q1,\text{EV}}$. À l'optimum, toute la qualité `Q1` ($10\text{ t}$) est mélangée avec $10\text{ t}$ de `Q2` pour produire $20\text{ t}$ d'`EV` à exactement $0,8\,\%$ d'acidité ; les $5\text{ t}$ restantes de `Q2` forment $5\text{ t}$ de `V` ($1,2\,\% \le 2,0\,\%$), et `VC` est nul. L'objectif atteint $20 \times 12\,000 + 5 \times 10\,000 = 290\,000\text{ DT}$. Ce cas est vérifié automatiquement par `pytest`.

**Jeu de référence simulé (mock M3, 4 sites × 6 semaines, $3\,053,4\text{ t}$ d'huile) :** le modèle se résout à l'optimalité en moins d'une seconde ($0,25\text{ s}$, 216 variables, 90 contraintes) et produit $2\,544,5\text{ t}$ d'Extra Vierge ($83,33\,\%$), $508,9\text{ t}$ de Vierge et $0\text{ t}$ de Vierge Courante, pour un objectif net de $35\,563\,238\text{ DT}$ (valeur brute $35\,622\,788\text{ DT}$ et coût de transport $59\,550\text{ DT}$).

---

## 4. Limite et amélioration envisagée

- **Limite :** le classement commercial d'une huile d'olive ne dépend pas uniquement de son taux d'acidité libre ; les normes réglementaires (Conseil Oléicole International) imposent également des seuils sur les peroxydes, l'absorption UV, la teneur en polyphénols et une évaluation organoleptique (absence de défauts au goût).
- **Amélioration :** ajouter une seconde contrainte linéaire de composition (par exemple sur la teneur minimale en polyphénols ou l'indice de peroxydes) et distinguer les flux d'huiles biologiques des huiles conventionnelles afin de mieux refléter les cahiers des charges à l'export.
