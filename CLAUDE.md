# CLAUDE.md — ZitFlow (projet RO, GL3, INSAT)

Lis ce fichier en entier avant toute tâche. Tout est en **français** (code commenté, noms, interface).

## À FAIRE AU DÉBUT DE CHAQUE SESSION (obligatoire, avant toute modification)

1. `git branch --show-current` : si la branche est **`main`**, ne modifie **aucun fichier**. Demande au membre son prénom
   et son numéro (1 à 9), puis `git pull` et `git checkout -b prenom-mX`. Ne travaille jamais directement sur `main`.
2. Déduis le module du membre (`mX` dans le nom de la branche). Tu ne touches qu'à son périmètre (règle n°1 ci-dessous).
3. Si `.venv` n'existe pas : guide l'installation (`python -m venv .venv` ; `.venv\Scripts\activate` sous Windows ou
   `source .venv/bin/activate` sous Mac/Linux ; `pip install -r requirements.txt` ; `python -m orchestrator.run_all reference`).
4. Lis `modules/mX_nom/README.md` (fiche du module) avant d'écrire du code.

## PENDANT LE TRAVAIL : le membre doit comprendre

Le membre sera interrogé sur son modèle à la validation (vendredi 11). Pour chaque variable, contrainte ou objectif
que tu écris, explique-le en une phrase en le reliant à la fiche (numéro de contrainte). Fais d'abord passer le
« test à la main » de la fiche. N'écris jamais un modèle entier sans l'expliquer.

## À LA FIN DE CHAQUE SESSION (dans cet ordre)

1. `python -m orchestrator.run_all reference`, `python tools/validate_contract.py reference` et `pytest` : tout doit passer.
2. Cocher les livrables terminés : `python tools/avancement.py <membre> <livrable> fini` (jamais à la main).
3. Commit clair (« M5 : ajout contrainte d'acidité »), `git push -u origin prenom-mX`, puis `gh pr create`.
4. Attendre la CI (`gh pr checks --watch`) ; **si elle est verte, le membre fusionne lui-même** :
   `gh pr merge --squash --delete-branch`. Si elle est rouge : corriger, ne jamais contourner la CI.
5. Conflit de fusion : demander l'aide du membre 9 (Raed). Jamais de `git push --force`, jamais de push sur `main`.

## Le projet en 5 lignes

ZitFlow est une suite d'aide à la décision en Python + gurobipy pour la filière huile d'olive en Tunisie.
Un groupe oléicole fictif (chiffres réels) traite 12 gouvernorats pendant 6 semaines de récolte.
9 modèles d'optimisation enchaînés (M1 à M9) décident de l'oliveraie au client.
Un orchestrateur lance la chaîne et gère 2 boucles de rétroaction ; une application Streamlit l'affiche.
Source de vérité : `docs/ZitFlow_Document_Detaille.pdf` (parties A à J), complétée par les décisions ci-dessous.

## La chaîne (partie A2)

```
M1 Localisation (PLNE) -> M2 Collecte (PL) -> M3 Production (PLM) <-> M4 Personnel (PLNE)
  -> M5 Mélange (PL) -> M6 Conditionnement (PLM) -> M7 Marchés (PL) -> M8 Ports (PLNE)
                                                                     -> M9 Tournées (PLNE)
Boucle 1 : manque > 0 dans M7 -> relancer M1 avec budget +10 %, puis toute la chaîne (3 fois max)
Boucle 2 : postes non couverts dans M4 -> réduire lignes_max de M3, relancer M3 + M4 (3 fois max)
```

## Règle n°1 : chacun dans son périmètre

- Tu ne modifies QUE : `modules/mX_*/` du membre, sa page `app/pages/`, et les fichiers de sa tâche commune (partie F).
- Fichier partagé (`common/`, `data/`, `mocks/`, `orchestrator/`, `tools/`, `CLAUDE.md`, `README.md` hors tableau
  d'avancement) : **propose le changement (texte + justification) sans l'appliquer**. Le membre ouvre une issue.
- Le contrat de données `common/contract.py` est **gelé le lundi 7 décembre à midi**. Après : plus aucun changement de colonnes.

## Conventions (parties B1, B2, B4)

- Horizon : semaines 1 à 6. Olives et huile en tonnes (`_t`, jamais de litres), argent en dinars (`_dt`),
  distances en km (`_km`), temps en minutes (`_min`, comptées depuis 6h00), acidité en % (`_pct`). Parts en fractions (0.14).
- CSV : UTF-8, séparateur `,`, point décimal, une ligne d'en-tête, pas de case vide.
- Identifiants : zones Z01–Z12 · huileries S01–S08 · qualités Q1–Q3 · produits EV, V, VC · formats BT, BD, VR ·
  lignes LC1, LC2 · marchés TN, IT, ES, FR, US, CN · ports P1 Sfax, P2 Sousse, P3 Radès · clients C01–C12 ·
  nœuds N01–N15 · usine = `params["usine"]` (S04).
- Distances : toujours `common.io.distance_km()` (haversine × `facteur_detour`).
- Prix de vente : toujours `common.io.prix_vente(id_produit, id_format, id_marche)` (vrac = prix du produit).
- Gurobi : `parametrer_gurobi(model, params)` (TimeLimit 60, MIPGap 0.02, OutputFlag 0).

## Format d'un module (décision du groupe, remplace la partie B4 du PDF)

- `optimizer.py` expose **`run(scenario="reference", params=None) -> dict`**
  (et NON `run(data_dir, inputs_dir, out_dir, params)` comme écrit en B4).
- `resoudre(donnees, params) -> dict` contient le modèle ; `run()` lit, appelle `resoudre`, écrit.
- Lire les autres modules avec `read_input(fichier, scenario)` (outputs/<scenario>/ sinon mocks/), les données avec `read_data()`.
- Écrire avec `write_output()` (vérifie le contrat) puis `write_metrics()` (format B5).
- **Aucune valeur numérique en dur** : tout vient de `data/*.csv` ou de `data/parametres.json` (`params`).
- **Toujours écrire `metrics.json`**, même si le modèle est infaisable (statut « infaisable », sorties vides avec les bonnes colonnes).
- `python -m modules.mX_nom.optimizer` doit tourner seul en moins de 60 s.
- Conventions de colonnes fixées par le groupe (`CONVENTIONS` dans `common/contract.py`) :
  `production.csv/olives_stockees_t` = olives MISES EN STOCK la semaine t ;
  `personnel.csv/lignes_max` = nb_lignes si aucun poste non couvert, sinon floor((perm + h + i) / postes_par_ligne_jour) ;
  `tournees.csv/charge_t` = quantité livrée au client « vers », 0 au retour au dépôt.

## Avant chaque Pull Request

1. `python -m orchestrator.run_all reference`
2. `python tools/validate_contract.py reference` → tout OK
3. `pytest` → aucun échec (retirer le `skip` de son test à la main dès que le modèle marche)
4. Cocher ses livrables avec la commande `python tools/avancement.py <membre> <livrable> <a_faire|fini|retard>`
   (ex. : `python tools/avancement.py 4 test fini` ; identifiants : `--liste`). Ne jamais éditer le tableau à la main.
5. Branche `prenom-mX`, jamais de push direct sur `main`. Commit clair : « M5 : ajout contrainte d'acidité ».
6. **Dès que la CI est verte, le membre fusionne lui-même sa Pull Request** : `gh pr merge --squash --delete-branch`
   (sans attendre le soir). Conflit de fusion → demander l'aide du membre 9, qui ne fusionne pas les PR des autres.

## Pour comprendre son module

Lire sa fiche dans la partie E du PDF, puis `modules/mX_*/README.md` (fiche recopiée + deadlines + test à la main).
Le « résultat de référence » de la fiche sert à vérifier l'ordre de grandeur. Ne jamais inventer de valeur :
si une donnée manque ou se contredit, le signaler au groupe.
