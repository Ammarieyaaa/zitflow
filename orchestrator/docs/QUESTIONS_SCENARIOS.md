# Questions ouvertes et incohérences relevées — Moteur de scénarios

Ce document recense les écarts entre le cahier des charges et le dépôt réel ainsi que les points à coordonner avec les autres membres (aucun fichier d'un autre membre n'a été modifié).

1. **Modules non encore implémentés sur la branche actuelle (M1, M3, M4, M6, M7, M8, M9)**
   - *Constat :* au moment du développement, seuls `M2` et `M5` sont implémentés ; les 7 autres modules lèvent encore `NotImplementedError` et utilisent leurs fichiers `mocks/` via `orchestrator/run_all.py`.
   - *Impact :* les perturbations qui ciblent M1, M3, M4, M6, M7, M8 ou M9 (en particulier S3, S5, S6, S8) sont bien appliquées et vérifiées dans l'espace de données isolé du scénario, mais leurs sorties finales restent figées aux valeurs `mock` tant que les modules correspondants ne sont pas implémentés. En revanche, l'impact réel de S1/S2/S4 sur M2 et de S7 sur M5 s'observe déjà.

2. **Intégration de `appliquer_scenario()` et des boucles dans `orchestrator/run_all.py` (Membre 7)**
   - *Constat :* `orchestrator/run_all.py` contient encore `# TODO (Membre 5 / Membre 7) : params = appliquer_scenario(scenario)` et les boucles 1 et 2 y sont commentées en TODO. De plus, `run_chain()` supprime `outputs/<scenario>/` avant d'exécuter M1 et ne prend pas de `data_dir` en argument, tandis que `common.io.read_data()` lit `common.io.DATA_DIR` (et `_tables_prix()` utilise `@lru_cache`).
   - *Adaptation sans modifier `run_all.py` ni `common/io.py` :* `scenario_engine.py` isole les données copiées dans `outputs/_scenarios_data/<dossier>/` et redirige temporairement `common.io.DATA_DIR` (en vidant `_tables_prix.cache_clear()`) autour de `run_chain(dossier, params=...)`.
   - *Coordination souhaitée avec le Membre 7 :* confirmer l'appel à `executer_scenario()` / `appliquer_scenario()` lorsque les boucles 1 et 2 seront intégrées dans `run_all.py`.

3. **Mécanisme d'interdiction de `S01` pour S3 (Panne à Sfax) dans M1 (Membre 1)**
   - *Constat :* `modules/m1_localisation/optimizer.py` est encore un squelette `TODO` et ne mentionne pas le nom du paramètre qui interdit un site (`y_S01 = 0`).
   - *Adaptation dans le moteur de scénarios :* S3 ajoute `"sites_interdits": ["S01"]` dans `parametres.json` (passé dans `params` à M1) **et** fixe `capacite_t_jour = 0.0` pour `S01` dans la copie de `sites_candidats.csv` (ce qui force M1 à ne rien affecter à `S01` tout en conservant les coordonnées de `S01` si M3 est encore simulé par mock).
   - *Coordination souhaitée avec le Membre 1 :* confirmer que M1 lira bien `params.get("sites_interdits", [])` pour imposer `y[s] == 0`.

4. **Paramètres de coût de transport pour S4 (Carburant +20 %)**
   - *Constat :* le document de mission mentionnait `cout_tkm` / `cout_tkm_olives` et `cout_km_camion`, en demandant de vérifier le paramètre utilisé par M5/M9. Dans `data/parametres.json` et la section j) du `README.md` racine, il existe trois clés : `cout_tkm_olives` (M1, M2), `cout_tkm_huile` (M5, M8) et `cout_km_camion` (M9).
   - *Choix appliqué :* S4 multiplie ces trois clés par `1,2`, conformément à la décision du groupe dans `README.md` § j).

5. **Cohérence de S1 et S2 entre `zones.csv` et `recolte.csv`**
   - *Constat :* dans `data/make_data.py`, `zones.csv` stocke `prevision_olives_t` et `apport_t`, tandis que `recolte.csv` (lu par M2) stocke `olives_t` par semaine. Ne modifier que `prevision_olives_t` laisserait M1 et M2 incohérents.
   - *Choix appliqué :* S1 (`× 0,7`) et S2 (`× 1,4`) appliquent le même facteur multiplicateur à `prevision_olives_t`, `apport_t` (`zones.csv`) et `olives_t` (`recolte.csv`).

6. **Calcul des KPI du tableau de bord (Membre 4) et signe de l'objectif de M3**
   - *Constat :* `app/pages/12_Tableau_de_bord.py` est encore un squelette `TODO`. Les 8 KPI ont donc été calculés dans `orchestrator/scenario_engine.py` (`extraire_kpis`) d'après le cahier des charges (`cout_total = M1+M2+M3+M4+M6+M8+M9`).
   - *Point d'attention :* d'après `modules/m3_production/README.md`, la fonction objectif réelle de M3 soustrait la valeur de l'huile produite (`- Σ v_q·ρ·...`), ce qui peut rendre `objectif` de M3 négatif (contrairement au mock M3). À harmoniser avec les Membres 3 et 4 (par exemple en ajoutant `cout_production_dt` dans `indicateurs` de M3).

7. **Identifiant de S0 (`S0` vs `reference`) dans `app/app.py`**
   - *Constat :* `app/app.py` (`lister_scenarios()`) commence sa liste par `"reference"` puis ajoute les `id` de `scenarios.json`.
   - *Choix appliqué :* dans `scenarios.json`, l'entrée `S0` déclare `"dossier": "reference"`, et `obtenir_scenario()` accepte aussi `"reference"` comme alias de `"S0"`. Ainsi S0 pointe toujours vers `outputs/reference/`.
