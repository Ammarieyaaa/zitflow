# Modèle M4 — Planning du personnel (Brouillon de section de rapport)

## 1. Description du problème

Le module **M4 (Planning du personnel)** se place juste après la production (M3). Chaque semaine de la campagne, M3 décide combien de **lignes de trituration** chaque huilerie ouverte fait tourner (`production.csv`, colonne `lignes_lancees`). Une ligne qui tourne jour et nuit demande **12 postes par jour** (4 ouvriers × 3 équipes de 8 h, paramètre `postes_par_ligne_jour`) : il faut donc trouver assez de personnes pour l'occuper.

Chaque huilerie dispose de **10 permanents**, déjà payés toute l'année. Pour compléter l'équipe, elle peut faire appel à deux sources :

- les **saisonniers**, payés au SMAG (21,336 DT/jour) et recrutés dans la région, avec au plus **30 candidats** disponibles par huilerie et par semaine ;
- les **intérimaires**, envoyés par une agence, plus chers (35 DT/jour) et limités à **6** par huilerie et par semaine.

Si les deux sources ne suffisent pas, le poste reste **vide**. Le modèle ne devient pas infaisable : le poste vide est compté et lourdement pénalisé (5 000 DT), puis signalé à M3 par la **boucle 2** de l'orchestrateur.

L'objectif de M4 est de déterminer, pour chaque huilerie ouverte et chaque semaine, le nombre de saisonniers et d'intérimaires à embaucher. Ce choix doit **couvrir tous les postes au moindre coût salarial**.

---

## 2. Formulation mathématique (PLNE)

### Ensembles
- $S^+$ : huileries ouvertes par M1 (`huileries_ouvertes.csv`, $|S^+| = 4$ dans le cas de référence).
- $T$ : semaines de récolte ($T = \{1, \dots, 6\}$).

### Paramètres (tous lus dans `data/parametres.json` ou dans les sorties de M3)
- $L_{s,t}$ : nombre de lignes lancées par l'huilerie $s$ la semaine $t$ (issu de M3).
- $k = 12$ : postes par ligne et par jour (`postes_par_ligne_jour`).
- $Req_{s,t} = k \cdot L_{s,t}$ : postes requis par jour.
- $Perm = 10$ : permanents par huilerie (`permanents`).
- $Pool = 30$ : candidats saisonniers disponibles (`pool_saisonniers`).
- $I_{max} = 6$ : intérimaires disponibles (`interim_max`).
- $SMAG = 21{,}336$ DT/jour : salaire d'un saisonnier (`smag_dt_jour`).
- $c_I = 35$ DT/jour : coût d'un intérimaire (`interim_dt_jour`).
- $\pi = 5\,000$ DT : pénalité par poste non couvert (`penalite_poste_non_couvert`).
- $J = 7$ : jours travaillés par semaine (`jours_semaine`).

### Variables de décision
$$h_{s,t} \in \mathbb{N}, \quad i_{s,t} \in \mathbb{N}, \quad e_{s,t} \in \mathbb{N} \qquad \forall s \in S^+, \; t \in T$$
- $h_{s,t}$ : saisonniers embauchés ;
- $i_{s,t}$ : intérimaires embauchés ;
- $e_{s,t}$ : postes laissés vides (variable d'écart).

Les variables sont **entières**, car on n'embauche pas 2,4 personnes. Le modèle est donc un programme linéaire en nombres entiers (PLNE).

### Fonction objectif
$$\min \; Z = \sum_{s \in S^+} \sum_{t \in T} \Big[ J \cdot \big( SMAG \cdot h_{s,t} + c_I \cdot i_{s,t} \big) + \pi \cdot e_{s,t} \Big]$$

La fonction minimise le coût salarial de la semaine (7 jours) des saisonniers et des intérimaires, plus la pénalité des postes vides. Les permanents ne sont **pas** dans l'objectif : ils sont payés quoi qu'il arrive, c'est un coût fixe qui ne dépend pas de la décision. Comme $\pi$ est beaucoup plus grand que le coût d'une personne, le solveur ne laisse un poste vide que s'il ne peut vraiment pas faire autrement.

### Contraintes
1. **Couverture des postes** : chaque poste requis est occupé par un permanent, un saisonnier ou un intérimaire, ou bien il est déclaré vide :
   $$Perm + h_{s,t} + i_{s,t} + e_{s,t} \ge Req_{s,t} \qquad \forall s \in S^+, \; t \in T$$
2. **Candidats saisonniers disponibles** :
   $$h_{s,t} \le Pool \qquad \forall s \in S^+, \; t \in T$$
3. **Intérimaires disponibles** :
   $$i_{s,t} \le I_{max} \qquad \forall s \in S^+, \; t \in T$$

**Ordre de remplissage obtenu à l'optimum :** les permanents d'abord (gratuits dans l'objectif), puis les saisonniers (21,336 DT), puis les intérimaires (35 DT), et en dernier recours les postes vides (5 000 DT).

**Taille du modèle :** il y a 3 variables et 3 contraintes par case (huilerie, semaine). Sur 4 huileries × 6 semaines = 24 cases, le modèle compte $3 \times 24 = 72$ variables et $72$ contraintes.

### Sortie et lien avec la chaîne (boucle 2)
Le module écrit `personnel.csv` (postes requis, effectif par type, postes vides et `lignes_max`) et `metrics.json`. La colonne `lignes_max` suit la convention du groupe :

$$lignes\_max_{s,t} = \begin{cases} nb\_lignes_s & \text{si } e_{s,t} = 0 \\ \left\lfloor \dfrac{Perm + h_{s,t} + i_{s,t}}{k} \right\rfloor & \text{sinon} \end{cases}$$

Si un poste reste vide, l'orchestrateur relance M3 avec ce nombre de lignes réduit, puis M4. Il le fait au plus 3 fois.

---

## 3. Validation : test à la main et résultats

**Test à la main (fiche) :** $Req = 24$ (2 lignes), $Perm = 10$, $Pool = 10$, $I_{max} = 6$.
- Il manque $24 - 10 = 14$ postes.
- On prend les 10 saisonniers disponibles, puis $14 - 10 = 4$ intérimaires.
- Aucun poste ne reste vide.
- Coût : $7 \times (21{,}336 \times 10 + 35 \times 4) = 7 \times 353{,}36 = 2\,473{,}52$ DT.

Le solveur retrouve exactement ce résultat (`test_m4.py`, vérifié par `pytest`).

**Test du manque :** $Req = 24$, $Pool = 5$, $I_{max} = 6$.
- Le modèle prend $h = 5$ et $i = 6$, et il reste $e = 3$ postes vides.
- Avec $10 + 5 + 6 = 21$ personnes, on ne peut faire tourner qu'une seule ligne : $\lfloor 21 / 12 \rfloor = 1$, donc `lignes_max` vaut 1.

Ce cas est aussi testé automatiquement.

**Scénario de référence (chaîne complète) :** le modèle se résout à l'optimalité en $0{,}03$ s (72 variables, 72 contraintes).
- Le plan embauche **312 saisonniers** au total sur les 24 cases (par exemple 14 par semaine à S01, qui fait tourner 2 lignes).
- Il n'embauche **aucun intérimaire** et ne laisse **aucun poste vide**.
- Le coût salarial est de $7 \times 21{,}336 \times 312 = 46\,597{,}82$ DT, soit l'ordre de grandeur attendu par la fiche (≈ 46 600 DT).

Comme aucun poste n'est vide, la boucle 2 ne se déclenche pas.

**Valeurs optimales des variables de décision** (`personnel.csv`) :

| $h^*_{s,t}$ (saisonniers) | t=1 | t=2 | t=3 | t=4 | t=5 | t=6 |
|---|---|---|---|---|---|---|
| S01 ($Req$ = 24) | 14 | 14 | 14 | 14 | 14 | 14 |
| S02 ($Req$ = 24) | 14 | 14 | 14 | 14 | 14 | 14 |
| S03 ($Req$ = 24) | 14 | 14 | 14 | 14 | 14 | 14 |
| S07 ($Req$ = 12 en t=1 et t=6, 24 sinon) | 2 | 14 | 14 | 14 | 14 | 2 |

$i^*_{s,t} = 0$ et $e^*_{s,t} = 0$ pour toutes les cases. Chaque valeur vérifie $h^* = Req - Perm$ (24 − 10 = 14, ou 12 − 10 = 2). La contrainte (1) est donc **saturée** : on n'embauche jamais plus que le besoin. La contrainte (2) n'est **jamais active** ($14 < 30$) : les saisonniers suffisent, et l'intérimaire, plus cher, n'est jamais utilisé.

Valeur de l'objectif : $Z^* = 7 \times 21{,}336 \times \sum h^* = 7 \times 21{,}336 \times 312 = 46\,597{,}82$ DT.

---

## 4. Limites et améliorations envisagées

- **Limite 1, personnel interchangeable :** le modèle traite tous les ouvriers comme identiques. En réalité, une ligne a besoin d'au moins un ouvrier qualifié (conduite du décanteur) qui touche une prime de technicité. Le **repos hebdomadaire** n'est pas modélisé non plus : on suppose 7 jours travaillés.
  **Amélioration :** ajouter une variable par compétence, avec une contrainte du type « au moins un qualifié par équipe », et un roulement de repos.
- **Limite 2, réserve de candidats fixe :** le même nombre de candidats saisonniers (30) est supposé disponible chaque semaine et dans chaque huilerie. Pourtant, toutes les huileries d'une même région recrutent dans le même bassin de main-d'œuvre, au même moment.
  **Amélioration :** remplacer la contrainte (2) par une contrainte par région, $\sum_{s \in \text{région}} h_{s,t} \le Pool_{\text{région},t}$.
- **Limite 3, boucle 2 qui peut osciller :** quand la main-d'œuvre est rare (scénario S6, avec 5 candidats et 3 intérimaires), `lignes_max` peut passer de 1 à 2 d'un passage à l'autre. En effet, une fois M3 limité à 1 ligne, M4 ne voit plus de poste vide et renvoie `nb_lignes`. La boucle s'arrête alors au bout de 3 passages sans s'être stabilisée.
  **Piste discutée avec le groupe :** calculer `lignes_max` à partir de la main-d'œuvre *disponible*, $\min\left(nb\_lignes, \left\lfloor (Perm + Pool + I_{max}) / k \right\rfloor\right)$, et non à partir de la main-d'œuvre *embauchée*.
