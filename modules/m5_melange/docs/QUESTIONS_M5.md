# Questions ouvertes et écarts constatés — Module M5

Ce document recense les différences constatées lors de la phase d'exploration entre le cahier des charges initial (document de mission / PDF) et l'état réel du dépôt partagé. Aucun fichier d'un autre membre n'a été modifié.

1. **Fonction `distance()` dans `data/utils.py`**
   - *Constat :* le cahier des charges mentionne une fonction `distance()` dans `data/utils.py`. Dans le dépôt actuel, `data/utils.py` réexporte `distance_km(lat1, lon1, lat2, lon2, facteur_detour=None)`, `haversine_km`, `load_params` et `read_data` depuis `common/io.py` (il n'existe pas de fonction nommée `distance()`).
   - *Adaptation dans M5 :* `optimizer.py` importe `distance_km` depuis `data/utils.py` via `importlib` (avec repli sur `common.io.distance_km`).
   - *Question au groupe :* confirmer que `distance_km` reste bien le nom officiel définitif (déjà utilisé par `common/io.py` et M2).

2. **Signature de `run()` et dossier de sortie par défaut**
   - *Constat :* la section 3.4 de la mission (issue de la partie B4 du PDF) mentionne `run(data_dir, inputs_dir, out_dir, params)` avec sortie par défaut dans `outputs/_m5_dev/`, alors que le dépôt (`CLAUDE.md`, `README.md` § i.1, `orchestrator/run_all.py`, `app/page_modele.py` et le squelette de `modules/m5_melange/optimizer.py`) impose `run(scenario="reference", params=None)` écrivant dans `outputs/<scenario>/m5_melange/`.
   - *Adaptation dans M5 :* `run()` supporte les deux signatures (par défaut `scenario="reference"`, et accepte aussi `run(data_dir, inputs_dir, out_dir, params)` en positionnel ou nommé). Lorsqu'elle est lancée sans arguments (`python -m modules.m5_melange.optimizer`), la sortie est écrite dans `outputs/reference/m5_melange/` afin d'être compatible avec `orchestrator/run_all.py` et `tools/validate_contract.py reference`.
   - *Question au groupe :* confirmer si le format `outputs/<scenario>/m5_melange/` suffit pour tous les cas, y compris les tests de développement.

3. **Emplacement de `metrics.json` quand des modules partagent un dossier**
   - *Constat :* dans le dépôt actuel, chaque module écrit dans son propre sous-dossier (`outputs/<scenario>/mX_nom/`), donc `metrics.json` n'entre pas en collision entre modules. Si un usage futur appelait plusieurs modules avec un `out_dir` plat commun, `metrics.json` serait écrasé.
   - *Adaptation dans M5 :* toute écriture de `metrics.json` passe par une fonction unique `ecrire_metrics(out_dir, metrics, scenario=...)`.
   - *Question au groupe :* faut-il conserver uniquement un sous-dossier par module, ou prévoir un nom préfixé (`metrics_M5.json`) en cas de dossier plat partagé ?

4. **Chemin du mock `production.csv`**
   - *Constat :* le document de mission évoque `mocks/production.csv`, alors que le dépôt place le fichier dans `mocks/m3_production/production.csv`.
   - *Adaptation dans M5 :* `charger_donnees()` cherche `outputs/<scenario>/m3_production/production.csv` puis `mocks/m3_production/production.csv` (et indique dans `hypotheses` la source utilisée).

5. **Source des coordonnées des sites et de l'usine (`huileries_ouvertes.csv` vs `sites_candidats.csv`)**
   - *Constat :* le commentaire TODO du squelette de `optimizer.py` suggérait de lire `huileries_ouvertes.csv` pour les coordonnées. Or `mocks/m1_localisation/huileries_ouvertes.csv` ne contient que les huileries ouvertes (`S01`, `S02`, `S03`, `S07`) et ne contient pas l'usine (`S04`).
   - *Adaptation dans M5 :* les coordonnées de tous les sites et de l'usine sont lues dans `data/sites_candidats.csv`, conformément à la spécification.

6. **Lignes à volume nul dans `produits_finis.csv`**
   - *Constat :* `mocks/m5_melange/produits_finis.csv` ne contient pas les lignes `VC` (dont le volume est 0), tandis que la spécification exige une ligne par couple `(produit, semaine)` même à volume 0 (avec `acidite_pct = 0.0`).
   - *Adaptation dans M5 :* `optimizer.py` génère systématiquement tous les couples `(id_produit, semaine)` avec `0.0` lorsque le volume est nul.

7. **Indicateurs de `metrics.json` dans les mocks vs spécification**
   - *Constat :* `mocks/m5_melange/metrics.json` contient 4 indicateurs (`volume_EV_t`, `volume_V_t`, `volume_VC_t`, `part_EV_pct`), tandis que la spécification en demande 6 (ajoutant `valeur_brute_dt` et `cout_transport_huile_dt`).
   - *Adaptation dans M5 :* `optimizer.py` écrit les 6 indicateurs ; `app/pages/5_M5_Melange.py` reste compatible même si un fichier mock n'en contient que 4.

8. **Vérification du résultat de référence avec les vraies sorties M1→M3**
   - *Constat :* au moment de la livraison de M5, les modules M1 et M3 ne sont pas encore implémentés sur la branche de base (`main` / `may`). Les sorties réelles de M3 ne sont donc pas disponibles dans `outputs/reference/` : seul le mock M3 (`mocks/m3_production/production.csv`) est disponible.
   - *Question au groupe :* vérifier à nouveau le contrôle de référence (attendu : EV ≈ 2 548 t / 83 %, V ≈ 510 t, VC = 0) dès que M1, M2 et M3 seront tous fusionnés sur `main`.
