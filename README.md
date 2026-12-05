<div align="center">

# 🫒 ZitFlow

### De l'oliveraie au client

*9 modèles d'optimisation enchaînés pour piloter la filière huile d'olive tunisienne*

<br/>

<img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.11+"/>
<img src="https://img.shields.io/badge/Gurobi-gurobipy-EE3524?style=for-the-badge" alt="Gurobi"/>
<img src="https://img.shields.io/badge/Streamlit-app-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white" alt="Streamlit"/>
<img src="https://img.shields.io/badge/Folium-carte-199900?style=for-the-badge&logo=leaflet&logoColor=white" alt="Folium"/>
<img src="https://img.shields.io/badge/Plotly-graphiques-3F4F75?style=for-the-badge&logo=plotly&logoColor=white" alt="Plotly"/>

<img src="https://github.com/Ammarieyaaa/zitflow/actions/workflows/ci.yml/badge.svg" alt="CI"/>
<img src="https://img.shields.io/badge/modules-3%20PL%20·%204%20PLNE%20·%202%20PLM-6a1b9a" alt="Modules"/>
<img src="https://img.shields.io/badge/tout%20pr%C3%AAt-mar%208%20d%C3%A9c.%20%C2%B7%2023h-d62728" alt="Tout prêt mardi 8 à 23h"/>

<br/>

**Projet de Recherche Opérationnelle · GL3 · INSAT · 9 étudiants**

[🫒 Le projet](#a-zitflow-en-5-lignes) ·
[📅 Dates](#b-dates-clés) ·
[👥 Équipe](#c-équipe) ·
[⏰ Deadlines](#d-deadlines-de-chaque-membre) ·
[📊 Avancement](#e-tableau-davancement) ·
[🚀 Installation](#g-installation-et-commandes) ·
[🌿 Git](#h-règles-git-partie-b6)

</div>

---

## a) ZitFlow en 5 lignes

> 🫒 ZitFlow est une suite d'aide à la décision en **Python + gurobipy** pour la filière huile d'olive en Tunisie.<br/>
> 🌍 Un groupe oléicole (fictif, construit sur des chiffres réels) collecte les olives de **12 gouvernorats** pendant les **6 semaines** de pointe de la campagne 2026/2027.<br/>
> 🧮 **9 modèles d'optimisation enchaînés** (PL, PLNE, PLM) décident où triturer, comment transporter, produire, embaucher, mélanger, conditionner, vendre, exporter et livrer.<br/>
> 🔁 Un **orchestrateur** lance la chaîne et gère **2 boucles de rétroaction**.<br/>
> 📊 Une **application Streamlit** (cartes Folium, graphiques Plotly, export Excel) affiche les résultats et compare **8 scénarios**.

### 🔗 La chaîne des modules

```mermaid
flowchart LR
    DATA[("📂 data/<br/>chiffres réels")]

    subgraph AMONT ["🌳 Amont : de l'oliveraie à l'huile"]
        direction LR
        M1["📍 M1 Localisation<br/>PLNE"]
        M2["🧺 M2 Collecte<br/>PL"]
        M3["🏭 M3 Production<br/>PLM"]
        M4["👷 M4 Personnel<br/>PLNE"]
    end

    subgraph AVAL ["🛒 Aval : de l'huile au client"]
        direction LR
        M5["🧪 M5 Mélange<br/>PL"]
        M6["🍾 M6 Conditionnement<br/>PLM"]
        M7["🌍 M7 Marchés<br/>PL"]
        M8["⚓ M8 Ports<br/>PLNE"]
        M9["🚚 M9 Tournées<br/>PLNE"]
    end

    DATA --> M1 --> M2 --> M3 --> M4
    M3 --> M5 --> M6 --> M7
    M7 --> M8
    M7 --> M9
    M4 -. "🔁 boucle 2 : postes non couverts<br/>moins de lignes (3 fois max)" .-> M3
    M7 -. "🔁 boucle 1 : manque sur contrat<br/>budget +10 % (3 fois max)" .-> M1

    classDef pl fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1b5e20
    classDef plne fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,color:#0d47a1
    classDef plm fill:#fff3e0,stroke:#ef6c00,stroke-width:2px,color:#e65100
    classDef data fill:#f3e5f5,stroke:#6a1b9a,stroke-width:2px,color:#4a148c
    class M2,M5,M7 pl
    class M1,M4,M8,M9 plne
    class M3,M6 plm
    class DATA data
```

<div align="center">

🟢 **PL** : programme linéaire · 🔵 **PLNE** : en nombres entiers · 🟠 **PLM** : mixte

</div>

| | Module | Type | La question à laquelle il répond |
| :-: | ------ | :--: | -------------------------------- |
| 📍 | **M1 Localisation** | 🔵 PLNE | Quelles huileries ouvrir, et quelle zone envoie ses olives à quelle huilerie ? |
| 🧺 | **M2 Collecte** | 🟢 PL | Combien de tonnes d'olives transporter de chaque zone vers chaque huilerie, chaque semaine ? |
| 🏭 | **M3 Production** | 🟠 PLM | Combien d'olives triturer chaque semaine, combien stocker, combien de lignes lancer ? |
| 👷 | **M4 Personnel** | 🔵 PLNE | Combien de saisonniers et d'intérimaires embaucher chaque semaine ? |
| 🧪 | **M5 Mélange** | 🟢 PL | Comment mélanger les huiles pour obtenir extra vierge, vierge et vierge courante ? |
| 🍾 | **M6 Conditionnement** | 🟠 PLM | Combien mettre en bouteilles, en bidons et en vrac, et quel format sur chaque ligne ? |
| 🌍 | **M7 Marchés** | 🟢 PL | Combien vendre sur chaque marché, chaque semaine ? |
| ⚓ | **M8 Ports** | 🔵 PLNE | Par quel port et quelle route exporter vers chaque pays ? |
| 🚚 | **M9 Tournées** | 🔵 PLNE | Quel trajet pour chaque camion qui livre les clients tunisiens ? |

> [!NOTE]
> 📖 **Source de vérité** : [`docs/ZitFlow_Document_Detaille.pdf`](docs/ZitFlow_Document_Detaille.pdf). Les décisions prises depuis sont listées en [section i)](#i-décisions-du-groupe-qui-complètent-le-pdf).

---

## b) Dates clés

```mermaid
gantt
    title Du samedi 5 au vendredi 11 décembre 2026
    dateFormat YYYY-MM-DD HH:mm
    axisFormat %d déc.
    tickInterval 1day

    section 🚀 Démarrage
    Cloner + installer + lire A à D      :a1, 2026-12-05 00:00, 2026-12-05 23:00
    Test à la main réussi                :a2, 2026-12-06 00:00, 2026-12-06 23:00

    section 🧮 Modules
    Coder son module                     :b1, 2026-12-06 00:00, 2026-12-07 23:00
    Gel du contrat                       :milestone, m1, 2026-12-07 12:00, 0d
    Chaîne complète                      :milestone, m2, 2026-12-07 23:00, 0d

    section 🔗 Intégration
    Boucles + scénarios + carte + KPI    :c1, 2026-12-08 00:00, 2026-12-08 23:00
    TOUT EST PRÊT                        :crit, milestone, m3, 2026-12-08 23:00, 0d

    section 📝 Rendu
    Rapport + compte rendu assemblés     :d1, 2026-12-09 00:00, 2026-12-09 20:00
    Rendu                                :crit, milestone, m4, 2026-12-10 20:00, 0d
    Validation                           :milestone, m5, 2026-12-11 00:00, 0d
```

| | Date | Étape |
| :-: | ---- | ----- |
| 🚀 | **sam 5 déc.** | Dépôt prêt, tout le monde a cloné et installé |
| 🧪 | **dim 6, 23h** | Test à la main de chaque module réussi |
| 🧊 | **lun 7, midi** | Gel du contrat de données (`common/contract.py`) |
| 🔗 | **lun 7, 23h** | Chaîne complète qui tourne |
| 🚨 | **MAR 8, 23h** | **TOUT EST PRÊT** |
| 📝 | mer 9, 20h | Rapport et compte rendu assemblés (marge et relecture) |
| 📦 | jeu 10, 20h | Rendu (un seul envoi pour le groupe) |
| 🎓 | ven 11 | Validation |

> [!IMPORTANT]
> 🧊 **Lundi 7 à midi**, le contrat de données est gelé : plus aucun changement de colonnes après.<br/>
> 🚨 **Mardi 8 à 23h**, tout doit être prêt. Mercredi, c'est la marge.

---

## c) Équipe

| Membre | Nom | Pseudo GitHub | Module | Type | Tâche commune |
| :----: | --- | ------------- | ------ | :--: | ------------- |
| 1 | Malek Gdara | | 📍 M1 Localisation | 🔵 PLNE | 🖥️ Structure Streamlit + Import |
| 2 | Malek Jlassi | | 🧺 M2 Collecte | 🟢 PL | 📂 Données + tableau des sources |
| 3 | | | 🏭 M3 Production | 🟠 PLM | ✅ Validateur + tests |
| 4 | Eya Ammari | | 👷 M4 Personnel | 🔵 PLNE | 📊 Tableau de bord + export Excel |
| 5 | May Nefzi | | 🧪 M5 Mélange | 🟢 PL | 🎛️ Moteur de scénarios |
| 6 | Maram Saidani | | 🍾 M6 Conditionnement | 🟠 PLM | 📝 Rapport + compte rendu |
| 7 | Mohamed Ali Frifita | | 🌍 M7 Marchés | 🟢 PL | 🔁 Orchestrateur + boucles |
| 8 | Mayssa Souihi | | ⚓ M8 Ports | 🔵 PLNE | 🗺️ Carte Folium |
| 9 | | | 🚚 M9 Tournées | 🔵 PLNE | 🌿 README, aide aux conflits de fusion, graphiques Plotly |

---

## d) Deadlines de chaque membre

| Membre | Livrable | Deadline |
| :----: | -------- | :------: |
| 👥 Tous | Cloner + installer + lire les parties A à D et sa fiche | sam 5, 23h |
| 👥 Tous | Test à la main de son module réussi | dim 6, 23h |
| 👥 Tous | Sa partie du rapport (modèle + limites) + son bloc du compte rendu (photo, nom, contribution) | **mar 8, 23h** |
| 📍 M1 | Structure Streamlit + modèle de page | dim 6, 23h |
| 📍 M1 | Module terminé (sortie + page) | lun 7, 14h |
| 📍 M1 | Page Import | lun 7, 23h |
| 🧺 M2 | Vérifier les données et les mocks (déjà générés) par rapport au PDF | sam 5, 23h |
| 🧺 M2 | Module terminé | lun 7, 16h |
| 🧺 M2 | Tableau sources et hypothèses | mar 8, 18h |
| 🏭 M3 | Module terminé | lun 7, 18h |
| 🏭 M3 | Validateur complet + 9 tests pytest | mar 8, 18h |
| 👷 M4 | Module terminé | lun 7, 20h |
| 👷 M4 | Tableau de bord + export Excel | mar 8, 18h |
| 🧪 M5 | Module terminé | lun 7, 20h |
| 🧪 M5 | Moteur de scénarios | mar 8, 14h |
| 🧪 M5 | 8 scénarios lancés | **mar 8, 23h** |
| 🍾 M6 | Gabarit du rapport + schéma d'architecture | dim 6, 23h |
| 🍾 M6 | Module terminé | lun 7, 22h |
| 🍾 M6 | Rapport + compte rendu assemblés | mer 9, 20h |
| 🌍 M7 | Module terminé | lun 7, 22h |
| 🌍 M7 | Orchestrateur v1 (chaîne complète) | lun 7, 23h |
| 🌍 M7 | Boucles 1 et 2 (aidé par le membre 8) | mar 8, 18h |
| ⚓ M8 | Carte Folium (avec les mocks) | lun 7, 23h |
| ⚓ M8 | Module terminé | mar 8, 12h |
| 🚚 M9 | Aide à la résolution des conflits de fusion | en continu |
| 🚚 M9 | Module terminé | mar 8, 12h |
| 🚚 M9 | README final + graphiques | **mar 8, 23h** |

---

## e) Tableau d'avancement

| Membre | 📖 Lecture + install<br/><sub>sam 5</sub> | 🧪 Test à la main<br/><sub>dim 6</sub> | 📝 Rapport + CR<br/><sub>mar 8</sub> | Livrable 1 | Livrable 2 | Livrable 3 |
| :----: | :-: | :-: | :-: | ---------- | ---------- | ---------- |
| 1 | ⬜ | ⬜ | ⬜ | ⬜ Structure Streamlit (dim 6) | ⬜ Module M1 (lun 7, 14h) | ⬜ Page Import (lun 7, 23h) |
| 2 | ⬜ | ⬜ | ⬜ | ⬜ Données et mocks vérifiés (sam 5) | ⬜ Module M2 (lun 7, 16h) | ⬜ Sources et hypothèses (mar 8, 18h) |
| 3 | ⬜ | ⬜ | ⬜ | ⬜ Module M3 (lun 7, 18h) | ⬜ Validateur + 9 tests (mar 8, 18h) | |
| 4 | ⬜ | ⬜ | ⬜ | ⬜ Module M4 (lun 7, 20h) | ⬜ Tableau de bord + Excel (mar 8, 18h) | |
| 5 | ⬜ | ⬜ | ⬜ | ⬜ Module M5 (lun 7, 20h) | ⬜ Moteur de scénarios (mar 8, 14h) | ⬜ 8 scénarios lancés (mar 8, 23h) |
| 6 | ⬜ | ⬜ | ⬜ | ⬜ Gabarit rapport + schéma (dim 6) | ⬜ Module M6 (lun 7, 22h) | ⬜ Rapport + CR assemblés (mer 9, 20h) |
| 7 | ⬜ | ⬜ | ⬜ | ⬜ Module M7 (lun 7, 22h) | ⬜ Orchestrateur v1 (lun 7, 23h) | ⬜ Boucles 1 et 2 (mar 8, 18h) |
| 8 | ⬜ | ⬜ | ⬜ | ⬜ Carte Folium (lun 7, 23h) | ⬜ Module M8 (mar 8, 12h) | |
| 9 | ⬜ | ⬜ | ⬜ | ⬜ Aide aux conflits de fusion (en continu) | ⬜ Module M9 (mar 8, 12h) | ⬜ README final + graphiques (mar 8, 23h) |

<div align="center">

⬜ **à faire** &nbsp;·&nbsp; ✅ **fini** &nbsp;·&nbsp; 🔴 **en retard**

</div>

> [!TIP]
> ✍️ **Règle : mettre à jour sa ligne à chaque Pull Request.** Chacun remplace « ⬜ » par « ✅ » quand un livrable est fini, et par « 🔴 » s'il est en retard.

---

## f) Rituels

<div align="center">

| 📤 Pull Request | ✅ Fusion | 🧩 Conflit | 🕘 Point du soir |
| :-------------: | :-------: | :--------: | :--------------: |
| **dès que c'est prêt** | **par son auteur, dès que la CI est verte** | **le membre 9 aide** | **21h · 15 min** |
| pousser son travail au moins chaque soir | `gh pr merge --squash --delete-branch`, sans attendre | quand une fusion est bloquée | Meet ou WhatsApp : ce que j'ai fini · ce que je fais demain · ce qui me bloque |

</div>

---

## g) Installation et commandes

> 🐍 Python **3.11 ou plus**.

```bash
git clone https://github.com/Ammarieyaaa/zitflow.git
cd zitflow
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # Mac / Linux (à la place de la ligne Windows)
pip install -r requirements.txt
```

| | But | Commande |
| :-: | --- | -------- |
| 📂 | Générer les données de référence (CSV + `data/zitflow.sqlite`) | `python data/make_data.py` |
| 🔗 | Lancer toute la chaîne M1 → M9 | `python -m orchestrator.run_all reference` |
| 🧮 | Lancer un seul module | `python -m modules.m5_melange.optimizer` |
| 🖥️ | Ouvrir l'application | `streamlit run app/app.py` |
| ✅ | Vérifier le contrat de données | `python tools/validate_contract.py reference` |
| 🧪 | Lancer les tests | `pytest` (ou `pytest modules/m5_melange` pour un module) |
| 🎭 | Regénérer les mocks | `python tools/make_mocks.py` |

> [!TIP]
> 🎭 **Mode mock** : tant qu'un module lève `NotImplementedError`, l'orchestrateur copie ses fichiers factices depuis `mocks/` et affiche le statut **mock**. La chaîne et l'application tournent dès le premier jour, sans attendre personne.

> [!NOTE]
> 🔑 **Licence Gurobi (partie B7)** : la version pip de gurobipy contient une licence limitée à 2 000 variables et 2 000 contraintes, et tous nos modèles passent dessous (M8, le plus gros, ≈ 1 290 variables). Pour aller plus loin, chacun peut obtenir gratuitement la licence académique « Named-User » : créer un compte académique sur gurobi.com, se connecter au réseau de l'INSAT, cliquer sur « Generate now » dans le portail, puis lancer la commande `grbgetkey` affichée. Ne jamais commiter de fichier `.lic`.

> [!TIP]
> 🤖 **Avec Claude Code** : ouvrir Claude Code à la racine du dépôt. Il lit automatiquement [`CLAUDE.md`](CLAUDE.md) (règles du projet). Lui demander de lire la fiche de son module : `modules/mX_nom/README.md`.

---

## h) Règles Git (partie B6)

> [!CAUTION]
> 🚫 **Jamais de push direct sur `main`.** Tout passe par une Pull Request, et la CI (données, chaîne, validateur, pytest) doit être verte. `main` est protégée : GitHub refuse les push directs.

```mermaid
gitGraph
    commit id: "main"
    branch prenom-m5
    checkout prenom-m5
    commit id: "M5 : variables"
    commit id: "M5 : contrainte d'acidité"
    checkout main
    merge prenom-m5 tag: "CI verte : fusion par son auteur"
```

- 🌿 Une branche par membre : **`prenom-mX`**.
- 📁 Chacun ne modifie que **son dossier** `modules/mX_*/`, **sa page** `app/pages/` et les fichiers de **sa tâche commune**. Pour un fichier partagé (`common/`, `data/`, `mocks/`, le contrat), ouvrir une issue et prévenir le groupe.
- ✍️ Messages de commit clairs : « M5 : ajout contrainte d'acidité », pas « update ».
- ✅ **Dès que la CI est verte, chacun fusionne lui-même sa Pull Request** (`gh pr merge --squash --delete-branch`), sans attendre le soir.
- 🧩 Si une fusion est bloquée par un conflit, le **membre 9 aide à le résoudre**.
- 🕗 Pousser son travail au moins chaque soir.

---

## i) Décisions du groupe qui complètent le PDF

> [!IMPORTANT]
> Ces décisions passent **avant** le PDF quand ils diffèrent.

**1️⃣ Signature des modules** : `run(scenario="reference", params=None) -> dict`. Elle **remplace** la signature `run(data_dir, inputs_dir, out_dir, params)` de la partie B4. Le modèle est dans `resoudre(donnees, params)`, que les tests à la main appellent directement.

**2️⃣ Paramètres complétés depuis les parties E et B4** : ils sont ajoutés à `data/parametres.json`, après les valeurs de la partie C3.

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

**3️⃣ Prix de vente** : la colonne prix de `marches.csv` est retirée. `data/prix_marches.csv` (id_marche, id_format, prix_dt_t) ne contient que les prix conditionnés : TN BT 13 500, TN BD 12 500, FR BT 16 500, US BT 17 000, CN BT 17 500. Pour le vrac (IT, ES), il n'y a pas de ligne : le prix est `prix_vrac_dt_t` du produit (`produits.csv`). On utilise toujours `common.io.prix_vente(id_produit, id_format, id_marche)`.

**4️⃣ Colonnes des fichiers que le PDF ne détaille pas**

<details>
<summary>📋 Voir les colonnes</summary>

<br/>

| Fichier | Colonnes |
| ------- | -------- |
| `qualites.csv` | id_qualite, acidite_pct, part_fraiches, part_stockees |
| `produits.csv` | id_produit, nom, acidite_max_pct, prix_vrac_dt_t |
| `formats.csv` | id_format, nom, cout_emballage_dt_t |
| `lignes_conditionnement.csv` | id_ligne, formats, capacite_t_sem, id_site |
| `ports.csv` | id_port, nom, lat, lon, capacite_t_sem, frais_dt_t, id_noeud |
| `fret.csv` | id_port, id_marche, fret_dt_t |
| `noeuds.csv` | id_noeud (N01–N15), nom, lat, lon |
| `arcs_routiers.csv` | de, vers, distance_km |

Les parts sont en fractions et les fenêtres des clients en minutes depuis 6h00. Les listes de formats et de produits sont séparées par « ; ».

</details>

**5️⃣ Organisation des sorties** : `outputs/<scenario>/<mX_nom>/` (CSV + `metrics.json`). Les mocks suivent la même organisation, dans `mocks/<mX_nom>/`. Un mock a le statut `"mock"`, que le validateur accepte avec un avertissement.

**6️⃣ Mocks** : ils sont complets sur 6 semaines pour les fichiers qui alimentent un autre module (collecte, production, personnel, mélange, produits_finis, conditionnement, ventes) et cohérents avec les résultats de référence de la partie E. Les autres en ont 5 à 15 lignes, sauf `huileries_ouvertes.csv`, qui en a 4, comme dans la référence.

**7️⃣** `data/zitflow.sqlite` est regénéré par `make_data.py` et n'est pas commité.

**8️⃣ Fusion des Pull Requests** : chacun fusionne sa propre Pull Request dès que la CI est verte. Le membre 9 ne fusionne plus les branches des autres : il aide à résoudre les conflits de fusion (remplace la règle de la partie B6).

---

## 🗂️ Structure du dépôt

```
zitflow/
├── 🧩 common/         contrat de données (contract.py) et entrées/sorties (io.py)   · partagé
├── 📂 data/           make_data.py, parametres.json, CSV de référence                · membre 2
├── 🎭 mocks/          faux fichiers de sortie, un dossier par module                 · membre 2
├── 🧮 modules/        m1_localisation … m9_tournees : optimizer.py, README.md (fiche), tests/
├── 🔁 orchestrator/   run_all.py (chaîne + boucles)                                  · membre 7
├── 🛠️ tools/          validate_contract.py (membre 3), make_mocks.py
├── 🖥️ app/            app.py (accueil), page_modele.py, pages/ (modules, Import, Carte, Scénarios, Tableau de bord)
├── 🧪 tests/          tests communs (données, contrat, mocks, orchestrateur, application)
├── 📝 report/         rapport, compte rendu, captures, photos                        · membre 6
└── 📖 docs/           document de travail détaillé (PDF)
```

---

## 📈 Mesures et résultats

> [!NOTE]
> Les résultats de chaque module seront ajoutés ici quand les modèles tourneront (membre 9). Pour l'instant, toute la chaîne tourne en mode **mock**.

---

<div align="center">

🫒 **ZitFlow** · Projet de Recherche Opérationnelle · GL3 · INSAT · 2026

<sub>Fait avec Python, gurobipy et beaucoup d'huile d'olive</sub>

</div>
