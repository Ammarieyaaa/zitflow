# ZitFlow – De l'oliveraie au client

Projet de Recherche Opérationnelle · GL3 · INSAT · 9 étudiants

## a) ZitFlow en 5 lignes

ZitFlow est une suite d'aide à la décision en **Python + gurobipy** pour la filière huile d'olive en Tunisie.
Un groupe oléicole (fictif, construit sur des chiffres réels) collecte les olives de 12 gouvernorats pendant les 6 semaines de pointe de la campagne 2026/2027.
**9 modèles d'optimisation enchaînés** (PL, PLNE, PLM) décident où triturer, comment transporter, produire, embaucher, mélanger, conditionner, vendre, exporter et livrer.
Un **orchestrateur** lance la chaîne et gère **2 boucles de rétroaction**.
Une **application Streamlit** (cartes Folium, graphiques Plotly, export Excel) affiche les résultats et compare 8 scénarios.

```
 data/ ──► M1 Localisation (PLNE) ──► M2 Collecte (PL) ──► M3 Production (PLM) ◄──► M4 Personnel (PLNE)
                ▲                                                │                      boucle 2 :
                │                                                ▼                      postes non couverts
                │                                          M5 Mélange (PL)              -> moins de lignes
                │                                                │                      (3 fois max)
                │                                                ▼
                │                                      M6 Conditionnement (PLM)
                │                                                │
                │   boucle 1 : manque sur contrat                ▼
                └── -> budget +10 % (3 fois max) ◄──────── M7 Marchés (PL)
                                                          │              │
                                                          ▼              ▼
                                                  M8 Ports (PLNE)   M9 Tournées (PLNE)
```

Source de vérité : [`docs/ZitFlow_Document_Detaille.pdf`](docs/ZitFlow_Document_Detaille.pdf). Les décisions prises depuis sont listées en [section i)](#i-décisions-du-groupe-qui-complètent-le-pdf).

## b) Dates clés

| Date | Étape |
| ---- | ----- |
| **sam 5 déc.** | Dépôt prêt, tout le monde a cloné et installé |
| **dim 6, 23h** | Test à la main de chaque module réussi |
| **lun 7, midi** | 🧊 Gel du contrat de données (`common/contract.py`) |
| **lun 7, 23h** | Chaîne complète qui tourne |
| **MAR 8, 23h** | 🚨 **TOUT EST PRÊT** |
| mer 9, 20h | Rapport et compte rendu assemblés (marge et relecture) |
| jeu 10, 20h | Rendu (un seul envoi pour le groupe) |
| ven 11 | Validation |

## c) Équipe

| Membre | Nom | Pseudo GitHub | Module | Type | Tâche commune |
| ------ | --- | ------------- | ------ | ---- | ------------- |
| 1 | Malek Gdara | | M1 Localisation | PLNE | Structure Streamlit + Import |
| 2 | Malek Jlassi | | M2 Collecte | PL | Données + tableau des sources |
| 3 | | | M3 Production | PLM | Validateur + tests |
| 4 | Eya Ammari | | M4 Personnel | PLNE | Tableau de bord + export Excel |
| 5 | May Nefzi | | M5 Mélange | PL | Moteur de scénarios |
| 6 | Maram Saidani | | M6 Conditionnement | PLM | Rapport + compte rendu |
| 7 | Mohamed Ali Frifita | | M7 Marchés | PL | Orchestrateur + boucles |
| 8 | Mayssa Souihi | | M8 Ports | PLNE | Carte Folium |
| 9 | | | M9 Tournées | PLNE | README, fusions Git, graphiques Plotly |

## d) Deadlines de chaque membre

| Membre | Livrable | Deadline |
| ------ | -------- | -------- |
| Tous | Cloner + installer + lire les parties A à D et sa fiche | sam 5, 23h |
| Tous | Test à la main de son module réussi | dim 6, 23h |
| Tous | Sa partie du rapport (modèle + limites) + son bloc du compte rendu (photo, nom, contribution) | mar 8, 23h |
| M1 | Structure Streamlit + modèle de page | dim 6, 23h |
| M1 | Module terminé (sortie + page) | lun 7, 14h |
| M1 | Page Import | lun 7, 23h |
| M2 | Vérifier données et mocks | sam 5, 23h |
| M2 | Module terminé | lun 7, 16h |
| M2 | Tableau sources et hypothèses | mar 8, 18h |
| M3 | Module terminé | lun 7, 18h |
| M3 | Validateur complet + 9 tests pytest | mar 8, 18h |
| M4 | Module terminé | lun 7, 20h |
| M4 | Tableau de bord + export Excel | mar 8, 18h |
| M5 | Module terminé | lun 7, 20h |
| M5 | Moteur de scénarios | mar 8, 14h |
| M5 | 8 scénarios lancés | mar 8, 23h |
| M6 | Gabarit du rapport + schéma d'architecture | dim 6, 23h |
| M6 | Module terminé | lun 7, 22h |
| M6 | Rapport + compte rendu assemblés | mer 9, 20h |
| M7 | Module terminé | lun 7, 22h |
| M7 | Orchestrateur v1 (chaîne complète) | lun 7, 23h |
| M7 | Boucles 1 et 2 (aidé par le membre 8) | mar 8, 18h |
| M8 | Carte Folium (avec les mocks) | lun 7, 23h |
| M8 | Module terminé | mar 8, 12h |
| M9 | Fusion des branches | chaque soir, 20h |
| M9 | Module terminé | mar 8, 12h |
| M9 | README final + graphiques | mar 8, 23h |

## e) Tableau d'avancement

| Membre | Lecture + install (sam 5) | Test à la main (dim 6) | Rapport + CR (mar 8) | Livrable 1 | Livrable 2 | Livrable 3 |
| ------ | :-----------------------: | :--------------------: | :------------------: | ---------- | ---------- | ---------- |
| 1 | ⬜ | ⬜ | ⬜ | ⬜ Structure Streamlit (dim 6) | ⬜ Module M1 (lun 7, 14h) | ⬜ Page Import (lun 7, 23h) |
| 2 | ⬜ | ⬜ | ⬜ | ⬜ Données et mocks vérifiés (sam 5) | ⬜ Module M2 (lun 7, 16h) | ⬜ Sources et hypothèses (mar 8, 18h) |
| 3 | ⬜ | ⬜ | ⬜ | ⬜ Module M3 (lun 7, 18h) | ⬜ Validateur + 9 tests (mar 8, 18h) | |
| 4 | ⬜ | ⬜ | ⬜ | ⬜ Module M4 (lun 7, 20h) | ⬜ Tableau de bord + Excel (mar 8, 18h) | |
| 5 | ⬜ | ⬜ | ⬜ | ⬜ Module M5 (lun 7, 20h) | ⬜ Moteur de scénarios (mar 8, 14h) | ⬜ 8 scénarios lancés (mar 8, 23h) |
| 6 | ⬜ | ⬜ | ⬜ | ⬜ Gabarit rapport + schéma (dim 6) | ⬜ Module M6 (lun 7, 22h) | ⬜ Rapport + CR assemblés (mer 9, 20h) |
| 7 | ⬜ | ⬜ | ⬜ | ⬜ Module M7 (lun 7, 22h) | ⬜ Orchestrateur v1 (lun 7, 23h) | ⬜ Boucles 1 et 2 (mar 8, 18h) |
| 8 | ⬜ | ⬜ | ⬜ | ⬜ Carte Folium (lun 7, 23h) | ⬜ Module M8 (mar 8, 12h) | |
| 9 | ⬜ | ⬜ | ⬜ | ⬜ Fusions du soir (20h) | ⬜ Module M9 (mar 8, 12h) | ⬜ README final + graphiques (mar 8, 23h) |

**Légende** : ⬜ à faire · ✅ fini · 🔴 en retard

> **Règle : mettre à jour sa ligne à chaque Pull Request.** Chacun remplace « ⬜ » par « ✅ » quand un livrable est fini, et par « 🔴 » s'il est en retard.

## f) Rituels

- 🕘 **Point de 15 min chaque soir à 21h** (Meet ou WhatsApp) : ce que j'ai fini, ce que je fais demain, ce qui me bloque.
- 📤 **Pull Request avant 20h** chaque soir.
- 🔀 **Fusion à 20h** par le membre 9, après le validateur (membre 3).

## g) Installation et commandes

Python **3.11 ou plus**.

```bash
git clone https://github.com/<proprietaire>/zitflow.git
cd zitflow
python -m venv .venv
.venv\Scripts\activate            # Windows
# source .venv/bin/activate       # macOS / Linux
pip install -r requirements.txt
```

| But | Commande |
| --- | -------- |
| Générer les données de référence (CSV + `data/zitflow.sqlite`) | `python data/make_data.py` |
| Lancer toute la chaîne M1 → M9 | `python -m orchestrator.run_all reference` |
| Lancer un seul module | `python -m modules.m5_melange.optimizer` |
| Ouvrir l'application | `streamlit run app/app.py` |
| Vérifier le contrat de données | `python tools/validate_contract.py reference` |
| Lancer les tests | `pytest` (ou `pytest modules/m5_melange` pour un module) |
| Regénérer les mocks | `python tools/make_mocks.py` |

Tant qu'un module lève `NotImplementedError`, l'orchestrateur copie ses fichiers factices depuis `mocks/` et affiche le statut **mock** : la chaîne et l'application tournent dès le premier jour.

**Licence Gurobi (partie B7)** : la version pip de gurobipy contient une licence limitée à 2 000 variables et 2 000 contraintes, et tous nos modèles passent dessous (M8, le plus gros, ≈ 1 290 variables). Pour aller plus loin, chacun peut obtenir gratuitement la licence académique « Named-User » : créer un compte académique sur gurobi.com, se connecter au réseau de l'INSAT, cliquer sur « Generate now » dans le portail, puis lancer la commande `grbgetkey` affichée. Ne jamais commiter de fichier `.lic`.

**Avec Claude Code** : ouvrir Claude Code à la racine du dépôt. Il lit automatiquement [`CLAUDE.md`](CLAUDE.md) (règles du projet). Lui demander de lire la fiche de son module : `modules/mX_nom/README.md`.

## h) Règles Git (partie B6)

- Une branche par membre : **`prenom-mX`**.
- 🚫 **Jamais de push direct sur `main`.** Tout passe par une Pull Request ; la CI (données, chaîne, validateur, pytest) doit être verte.
- Chacun ne modifie que **son dossier** `modules/mX_*/`, **sa page** `app/pages/` et les fichiers de **sa tâche commune**. Pour un fichier partagé (`common/`, `data/`, `mocks/`, le contrat), ouvrir une issue et prévenir le groupe.
- Messages de commit clairs : « M5 : ajout contrainte d'acidité », pas « update ».
- Chaque soir avant 20h : pousser son travail. Le membre 9 fusionne après le validateur (membre 3).

## i) Décisions du groupe qui complètent le PDF

1. **Signature des modules** : `run(scenario="reference", params=None) -> dict`. Elle **remplace** la signature `run(data_dir, inputs_dir, out_dir, params)` de la partie B4. Le modèle est dans `resoudre(donnees, params)`, que les tests à la main appellent directement.
2. **Paramètres complétés depuis les parties E et B4** : ils sont ajoutés à `data/parametres.json`, après les valeurs de la partie C3.

   | Clé | Valeur | Origine |
   | --- | ------ | ------- |
   | `jours_saison` | 42 | M1 : H = 42 jours |
   | `jours_semaine` | 7 | M2, M3 : capacité × 7 |
   | `profil_recolte` | [0.14, 0.17, 0.19, 0.19, 0.17, 0.14] | C2 : profil hebdomadaire |
   | `penalite_format_manque_dt_t` | 3000 | M6 : μ |
   | `cout_km_camion` | 1.2 | M9 : c (clé utilisée par le scénario S4) |
   | `big_m` | 2000 | M9 : M |
   | `gurobi_time_limit` | 60 | B4 |
   | `gurobi_mip_gap` | 0.02 | B4 |

3. **Prix de vente** : la colonne prix de `marches.csv` est retirée. `data/prix_marches.csv` (id_marche, id_format, prix_dt_t) ne contient que les prix conditionnés : TN BT 13 500, TN BD 12 500, FR BT 16 500, US BT 17 000, CN BT 17 500. Pour le vrac (IT, ES), il n'y a pas de ligne : le prix est `prix_vrac_dt_t` du produit (`produits.csv`). On utilise toujours `common.io.prix_vente(id_produit, id_format, id_marche)`.
4. **Colonnes des fichiers que le PDF ne détaille pas** : `qualites.csv` (id_qualite, acidite_pct, part_fraiches, part_stockees), `produits.csv` (id_produit, nom, acidite_max_pct, prix_vrac_dt_t), `formats.csv` (id_format, nom, cout_emballage_dt_t), `lignes_conditionnement.csv` (id_ligne, formats, capacite_t_sem, id_site), `ports.csv` (id_port, nom, lat, lon, capacite_t_sem, frais_dt_t, id_noeud), `fret.csv` (id_port, id_marche, fret_dt_t), `noeuds.csv` (id_noeud N01–N15, nom, lat, lon), `arcs_routiers.csv` (de, vers, distance_km). Les parts sont en fractions et les fenêtres des clients en minutes depuis 6h00. Les listes de formats et de produits sont séparées par « ; ».
5. **Organisation des sorties** : `outputs/<scenario>/<mX_nom>/` (CSV + `metrics.json`). Les mocks suivent la même organisation, dans `mocks/<mX_nom>/`. Un mock a le statut `"mock"`, que le validateur accepte avec un avertissement.
6. **Mocks** : ils sont complets sur 6 semaines pour les fichiers qui alimentent un autre module (collecte, production, personnel, mélange, produits_finis, conditionnement, ventes) et cohérents avec les résultats de référence de la partie E. Les autres en ont 5 à 15 lignes, sauf `huileries_ouvertes.csv`, qui en a 4, comme dans la référence.
7. `data/zitflow.sqlite` est regénéré par `make_data.py` et n'est pas commité.

## Structure du dépôt

```
common/        contrat de données (contract.py) et entrées/sorties (io.py)  — partagé
data/          make_data.py, parametres.json, CSV de référence               — membre 2
mocks/         faux fichiers de sortie, un dossier par module                — membre 2
modules/       m1_localisation … m9_tournees : optimizer.py, README.md (fiche), tests/
orchestrator/  run_all.py (chaîne + boucles)                                 — membre 7
tools/         validate_contract.py (membre 3), make_mocks.py
app/           app.py (accueil), page_modele.py, pages/ (une par module + Import, Carte, Scénarios, Tableau de bord)
tests/         tests communs (données, contrat, mocks, orchestrateur, application)
report/        rapport, compte rendu, captures, photos                       — membre 6
docs/          document de travail détaillé (PDF)
```

## Mesures et résultats

Les résultats de chaque module seront ajoutés ici quand les modèles tourneront (membre 9). Pour l'instant, toute la chaîne tourne en mode **mock**.
