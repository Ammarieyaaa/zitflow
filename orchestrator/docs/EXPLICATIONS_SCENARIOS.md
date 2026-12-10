# Explications simples du moteur de scénarios (pour l'oral)

Ce document explique le fonctionnement du **moteur de scénarios** (tâche commune du Membre 5) en français simple, pour que tu puisses le présenter et répondre aux questions du jury.

---

## 1. Qu'est-ce qu'un scénario dans ZitFlow ?

Un **scénario** est une simulation d'une situation réaliste (crise climatique, panne d'usine, hausse du carburant, changement de norme, etc.) obtenue en modifiant **uniquement les paramètres concernés** dans les données d'entrée, puis en relançant toute la chaîne d'optimisation M1 → M9.

---

## 2. Pourquoi comparer plusieurs scénarios ?

En Recherche Opérationnelle, une solution optimale n'est utile que si l'on sait comment elle réagit quand la réalité change (**analyse de sensibilité / aide à la décision**) :
- Que se passe-t-il si une huilerie tombe en panne ?
- Faut-il agrandir une ligne d'embouteillage pour gagner en marge ?
- Quel est l'impact d'une norme d'acidité plus stricte sur les ventes d'Extra Vierge ?

Comparer les scénarios permet aux dirigeants de mesurer l'impact financier (`Coût`, `Recette`, `Marge`) et opérationnel (`Olives perdues`, `Part EV`, `Contrats honorés`, `Km parcourus`) avant de décider.

---

## 3. Le rôle de S0 (Référence)

**S0 – Référence** représente la campagne oléicole normale (sans aucune perturbation). Ses résultats sont enregistrés dans `outputs/reference/` et servent d'étalon pour calculer toutes les différences (`Scénario − S0`) et variations (`(Scénario − S0) / S0 × 100`).

---

## 4. Présentation des huit scénarios (S1 à S8)

| ID | Nom | Modification exacte | Modules surtout touchés | Effet attendu |
| :-: | --- | --- | --- | --- |
| **S1** | Sécheresse | `prevision_olives_t × 0,7` (ainsi que `apport_t` et `recolte.csv`) | M1 → M9, Boucle 1 | Moins d'olives et d'EV, ~3 huileries au lieu de 4, risque de manque sur contrats |
| **S2** | Récolte record | `prevision_olives_t × 1,4` et `budget_ouverture_dt = 1 100 000 DT` | M1, M2, M3 | Plus d'huileries (~6) mais pertes d'olives possibles au pic |
| **S3** | Panne à Sfax | `S01` interdit (`sites_interdits = ["S01"]` et capacité S01 = 0) | M1, M2, M3 | M1 ouvre d'autres huileries pour remplacer Sfax |
| **S4** | Carburant +20 % | `cout_tkm_olives × 1,2`, `cout_tkm_huile × 1,2`, `cout_km_camion × 1,2` | M1, M2, M5, M8, M9 | Hausse des coûts logistiques, flux/tournées recalculés |
| **S5** | Boom de l'export | `demande_t_sem × 1,25` sur `IT, ES, FR, US, CN` (`TN` inchangé) | M6, M7, M8 | Ventes limitées par l'huile disponible et le conditionnement |
| **S6** | Manque de main-d'œuvre | `pool_saisonniers = 5` (au lieu de 30), `interim_max = 3` (au lieu de 6) | M4, M3, Boucle 2 | Postes non couverts, réduction des lignes (`lignes_max`), stockage |
| **S7** | Norme plus stricte | `acidite_max_pct` de `EV` : `0,8 % → 0,6 %` (`produits.csv`) | M5, M6, M7 | Moins d'Extra Vierge, bascule vers V/VC, baisse possible des recettes |
| **S8** | 2e ligne d'embouteillage | Capacité `LC1` : `120 → 200 t/sem` (`lignes_conditionnement.csv`) | M6, M7 | Moins de manque en bouteilles, hausse possible de la marge |

---

## 5. Comment fonctionne `orchestrator/scenarios.json` ?

C'est un **fichier de configuration centralisé** qui décrit S0 à S8 au format JSON. Chaque entrée contient : `id`, `dossier`, `nom`, `description`, `modules_impactes`, `fichier_concerne`, `parametres_modifies`, `modifications` (liste d'opérations `multiply` ou `set`, avec éventuellement un `filtre` sur certaines lignes) et `effets_attendus`.  
Ni `scenario_engine.py` ni la page Streamlit ne codent les scénarios en dur : tout est lu dynamiquement depuis `scenarios.json`.

---

## 6. Comment fonctionne `appliquer_scenario()` ?

1. Charge et valide la définition du scénario demandé depuis `scenarios.json`.
2. Copie proprement les fichiers `.csv` et `.json` depuis `data/` vers un espace de travail isolé (`outputs/_scenarios_data/<dossier>/`).
3. Applique chaque modification déclarée (dans le JSON ou les colonnes CSV filtrées).
4. Relit le fichier modifié sur disque pour **vérifier automatiquement** que la valeur obtenue correspond bien à l'attendu.
5. Prépare le dossier de sortie `outputs/<dossier>/` et renvoie les chemins + paramètres chargés.

---

## 7. Comment les données sont-elles copiées et protégées ?

- Le dossier officiel `data/` et les `mocks/` sont **strictement en lecture seule** : `appliquer_scenario()` ne les modifie jamais.
- Avant chaque copie, l'ancien dossier temporaire `outputs/_scenarios_data/<dossier>/` est supprimé (`shutil.rmtree`) puis recréé depuis `data/` : ainsi, **relancer deux fois S1 ne fait pas `0,7 × 0,7 = 0,49`**, cela repart toujours de `1,0 × 0,7`.
- Chaque scénario a son propre dossier de données et son propre dossier de sortie (`outputs/reference/`, `outputs/S1/`, ..., `outputs/S8/`).

---

## 8. Comment le scénario est exécuté par l'orchestrateur ?

`executer_scenario(scenario_id)` :
1. Appelle `appliquer_scenario(scenario_id)`.
2. Redirige temporairement `common.io.DATA_DIR` vers `outputs/_scenarios_data/<dossier>/` (et vide le cache `_tables_prix` de `common/io.py`) grâce à un gestionnaire de contexte `try ... finally`.
3. Appelle **directement** `orchestrator.run_all.run_chain(scenario=dossier, params=params)` codé par le Membre 7 (ce qui préserve les boucles 1 et 2 et le repli mock si un module n'est pas encore codé).
4. Restaure toujours `common.io.DATA_DIR` vers `data/` dans le `finally`, même en cas d'erreur.

---

## 9. Comment les KPI sont récupérés ?

`extraire_kpis()` lit les `metrics.json` et les CSV réels produits dans `outputs/<dossier>/` :
- **Coût total** : somme des objectifs de `M1 + M2 + M3 + M4 + M6 + M8 + M9` (uniquement si tous ces modules ont une solution valide).
- **Recette totale** : `recette_dt` de `M7` (ou somme de `ventes.csv`).
- **Marge nette** : `Recette totale − Coût total`.
- **Olives perdues** (tonnes et %) : indicateurs de `M2`.
- **Utilisation des huileries (%)** : olives reçues (`collecte.csv`) ÷ capacité totale ouverte (`huileries_ouvertes.csv × 7 × 6`).
- **Part d'EV (%)** : indicateur `part_EV_pct` de `M5` (ou calcul sur `produits_finis.csv`).
- **Contrats honorés (%)** : `(contrats_min − manques) / contrats_min × 100` depuis `manques.csv` et `marches.csv`.
- **Distance parcourue (km)** : indicateur `km` de `M9` (ou somme de `tournees.csv`).

Si un module est manquant ou `infaisable`, le KPI correspondant vaut `None` (affiché `N/A`), **jamais un zéro artificiel**.

---

## 10. Comment les différences sont calculées ?

`calculer_comparaison(kpis_scenario, kpis_ref)` calcule pour chaque KPI :
- `Différence = Valeur scénario − Valeur S0`
- `Variation (%) = (Différence / Valeur S0) × 100` si `Valeur S0 ≠ 0` (sinon `None` → affiché `N/A` pour éviter toute division par zéro, par exemple quand les olives perdues de S0 valent 0).

---

## 11. Comment fonctionne la page Streamlit ?

`app/pages/11_Scenarios.py` suit la charte visuelle de `app/page_modele.py` et propose :
1. La présentation de S0 et le catalogue complet S0–S8 chargé depuis `scenarios.json`.
2. La sélection d'un scénario, le détail de ses modifications et des boutons pour exécuter S0 ou le scénario choisi.
3. Les cartes `st.metric` avec écarts par rapport à S0 et le statut exact des modules (réels vs mock vs infaisables).
4. Le tableau comparatif complet S0 contre le scénario choisi.
5. Une comparaison multi-scénarios avec 6 graphiques Plotly dynamiques (coûts/recettes, marge, olives perdues, part EV, contrats honorés, utilisation des huileries), tracés uniquement si les données existent.

---

## 12. Comment ajouter un nouveau scénario ?

Il suffit d'ajouter un objet dans le tableau `"scenarios"` de `orchestrator/scenarios.json` avec les mêmes clés (`id`, `dossier`, `nom`, `description`, `modules_impactes`, `fichier_concerne`, `parametres_modifies`, `modifications`, `effets_attendus`). Aucun code Python n'a besoin d'être modifié.

---

## 13. Comment lancer les tests ?

Depuis la racine du dépôt (dans `.venv`) :
```bash
pytest orchestrator/tests/test_scenarios.py -v
```

---

## 14. Comment exécuter manuellement un scénario en Python ?

```python
from orchestrator.scenario_engine import executer_scenario, extraire_kpis, calculer_comparaison

executer_scenario("S0")
bilan_s7 = executer_scenario("S7")
comp = calculer_comparaison(bilan_s7["kpis"], extraire_kpis("S0"))
print(comp)
```

---

## 15. 8 questions probables d'un correcteur (et réponses)

1. **Comment garantissez-vous que les données de référence `data/` ne sont jamais altérées ?**
   `appliquer_scenario()` copie d'abord les fichiers de `data/` dans un dossier isolé (`outputs/_scenarios_data/<dossier>/`) avant d'appliquer la moindre modification. Les tests T2 et T11 vérifient par empreinte binaire que `data/` reste strictement identique.

2. **Que se passe-t-il si on lance deux fois de suite S1 (Sécheresse) ? Est-ce cumulatif ?**
   Non : `copier_donnees_reference()` supprime le dossier temporaire du scénario puis recopie les données propres depuis `data/` à chaque appel. Testé par T12.

3. **Pourquoi ne pas simplement appeler `run_chain("S7")` sans rediriger `DATA_DIR` ?**
   Parce que la plupart des modules (`M1` à `M9`) appellent `common.io.read_data("produits.csv")` qui lit par défaut dans `common.io.DATA_DIR` (c'est-à-dire `data/`), et `common/io.py` met en cache les prix dans `_tables_prix()`. Sans redirection temporaire de `DATA_DIR` ni purge du cache, M5 continuerait de lire `0,8 %` au lieu de `0,6 %`.

4. **Pourquoi stockez-vous les données copiées dans `outputs/_scenarios_data/` plutôt que dans `outputs/<scenario>/data/` ?**
   Parce que `orchestrator/run_all.py` exécute `shutil.rmtree(OUTPUTS_DIR / scenario)` au début de `run_chain()`. Mettre les données dans `outputs/<scenario>/` les ferait effacer juste avant le lancement de M1 !

5. **Comment gérez-vous une référence nulle dans le calcul de la variation en % ?**
   Si `abs(valeur_S0) <= 1e-12`, aucune division n'est effectuée : `variation_pct` vaut `None` et s'affiche `N/A` dans le tableau comparatif.

6. **Que faites-vous si un module plante ou est infaisable lors d'un scénario ?**
   Les KPI qui dépendent de ce module valent `None` (`N/A`), `est_complet` passe à `False`, la liste des modules en échec ou infaisables est remontée et affichée en alerte dans Streamlit, sans jamais inventer de zéros artificiels.

7. **Pourquoi S2 augmente-t-il aussi `budget_ouverture_dt` à 1 100 000 DT ?**
   Avec +40 % d'olives, 4 huileries ne suffisent plus à absorber la récolte (capacité insuffisante) et l'ouverture de sites supplémentaires (~6 huileries) dépasse le budget initial de 800 000 DT : sans relever le budget, M1 deviendrait infaisable.

8. **Dans S4 (Carburant +20 %), pourquoi modifier trois paramètres dans `parametres.json` ?**
   D'après `data/parametres.json` et la décision du groupe (`README.md` § j), le coût de transport est réparti en trois clés : `cout_tkm_olives` (M1, M2), `cout_tkm_huile` (M5, M8) et `cout_km_camion` (M9). Multiplier les trois par `1,2` répercute bien la hausse de 20 % sur tous les modules de transport concernés.
