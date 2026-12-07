<div align="center">

<img src="https://api.iconify.design/game-icons/olive.svg?color=%236b8e23&width=84&height=84" width="84" height="84"/>

# ZitFlow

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

[<img src="https://api.iconify.design/lucide/rocket.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> Démarrage rapide](#-démarrage-rapide-à-lire-avant-tout) ·
[<img src="https://api.iconify.design/game-icons/olive.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> Le projet](#a-zitflow-en-5-lignes) ·
[<img src="https://api.iconify.design/lucide/calendar-days.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> Dates](#b-dates-clés) ·
[<img src="https://api.iconify.design/lucide/users.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> Équipe](#c-équipe) ·
[<img src="https://api.iconify.design/lucide/alarm-clock.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> Deadlines](#d-deadlines-de-chaque-membre) ·
[<img src="https://api.iconify.design/lucide/chart-column.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> Avancement](#e-tableau-davancement) ·
[<img src="https://api.iconify.design/lucide/rocket.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> Installation](#g-installation-et-commandes) ·
[<img src="https://api.iconify.design/lucide/git-branch.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> Git](#h-règles-git-partie-b6)

</div>

---

## <img src="https://api.iconify.design/lucide/rocket.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> Démarrage rapide (à lire avant tout)

> [!IMPORTANT]
> Ces 5 étapes et ces 3 règles sont **obligatoires pour tout le monde**, même si vous travaillez avec un agent IA.

**Installation en 5 étapes**

1. **Cloner** le dépôt (accepter d'abord l'invitation reçue dans vos mails GitHub) :
   ```bash
   git clone https://github.com/Ammarieyaaa/zitflow.git
   cd zitflow
   ```
2. **Créer l'environnement** puis l'activer :
   ```bash
   python -m venv .venv
   .venv\Scripts\activate          # Windows
   source .venv/bin/activate       # Mac / Linux (à la place de la ligne Windows)
   ```
3. **Installer** :
   ```bash
   pip install -r requirements.txt
   ```
4. **Tester** (les 9 modules tournent en mode « mock ») :
   ```bash
   python -m orchestrator.run_all reference
   ```
5. **Créer sa branche** (exemple : `may-m5`) :
   ```bash
   git checkout -b prenom-mX
   ```

Ensuite : lire la fiche de son module, `modules/mX_nom/README.md`, puis coder **avec l'outil de votre choix** (seul, Claude Code, ChatGPT…). Claude Code lit [`CLAUDE.md`](CLAUDE.md) tout seul ; avec un chat comme ChatGPT, **collez-lui d'abord le contenu de `CLAUDE.md`** : il y trouvera les règles du projet.

**Les 3 règles**

| | Règle | Commande |
| :-: | ----- | -------- |
| <img src="https://api.iconify.design/lucide/ban.svg?color=%23d62728&width=16&height=16" width="16" height="16" align="top"/> | **Jamais de push direct sur `main`** : tout passe par une Pull Request. | `git push -u origin prenom-mX` puis `gh pr create` |
| <img src="https://api.iconify.design/lucide/git-merge.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> | **Dès que la CI est verte, vous fusionnez vous-même votre Pull Request.** En cas de conflit, Raed (membre 9) aide à le résoudre. | `gh pr merge --squash --delete-branch` |
| <img src="https://api.iconify.design/lucide/list-checks.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> | **Pour cocher un livrable, utilisez la commande**, ne modifiez pas le tableau à la main. La liste des livrables : `python tools/avancement.py --liste`. | `python tools/avancement.py 5 test fini` |

**Les dates**

| Quand | Quoi |
| ----- | ---- |
| **Samedi 5, 23h** | Dépôt cloné et installé, parties A à D et sa fiche lues |
| **Dimanche 6, 23h** | Test à la main de son module réussi |
| **Lundi 7, midi** | Gel du contrat de données |
| **Mardi 8, 23h** | **Tout est prêt** |
| Jeudi 10, 20h | Rendu |
| Vendredi 11 | Validation : chacun doit savoir expliquer son modèle |

> [!WARNING]
> **Vous travaillez avec une IA (Claude Code, ChatGPT ou autre) ?** Elle doit respecter ces règles, mais **c'est vous qui serez interrogé vendredi**. Demandez-lui d'expliquer chaque variable et chaque contrainte qu'elle écrit, et refaites le test à la main de votre fiche vous-même.

---

## a) ZitFlow en 5 lignes

> <img src="https://api.iconify.design/game-icons/olive.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> ZitFlow est une suite d'aide à la décision en **Python + gurobipy** pour la filière huile d'olive en Tunisie.<br/>
> <img src="https://api.iconify.design/lucide/globe.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> Un groupe oléicole (fictif, construit sur des chiffres réels) collecte les olives de **12 gouvernorats** pendant les **6 semaines** de pointe de la campagne 2026/2027.<br/>
> <img src="https://api.iconify.design/lucide/calculator.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> **9 modèles d'optimisation enchaînés** (PL, PLNE, PLM) décident où triturer, comment transporter, produire, embaucher, mélanger, conditionner, vendre, exporter et livrer.<br/>
> <img src="https://api.iconify.design/lucide/repeat.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> Un **orchestrateur** lance la chaîne et gère **2 boucles de rétroaction**.<br/>
> <img src="https://api.iconify.design/lucide/chart-column.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> Une **application Streamlit** (cartes Folium, graphiques Plotly, export Excel) affiche les résultats et compare **8 scénarios**.

### <img src="https://api.iconify.design/lucide/link.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> La chaîne des modules

```mermaid
flowchart LR
    DATA[("data/<br/>chiffres réels")]

    subgraph AMONT ["Amont : de l'oliveraie à l'huile"]
        direction LR
        M1["M1 Localisation<br/>PLNE"]
        M2["M2 Collecte<br/>PL"]
        M3["M3 Production<br/>PLM"]
        M4["M4 Personnel<br/>PLNE"]
    end

    subgraph AVAL ["Aval : de l'huile au client"]
        direction LR
        M5["M5 Mélange<br/>PL"]
        M6["M6 Conditionnement<br/>PLM"]
        M7["M7 Marchés<br/>PL"]
        M8["M8 Ports<br/>PLNE"]
        M9["M9 Tournées<br/>PLNE"]
    end

    DATA --> M1 --> M2 --> M3 --> M4
    M3 --> M5 --> M6 --> M7
    M7 --> M8
    M7 --> M9
    M4 -. "boucle 2 : postes non couverts<br/>moins de lignes (3 fois max)" .-> M3
    M7 -. "boucle 1 : manque sur contrat<br/>budget +10 % (3 fois max)" .-> M1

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

<img src="https://img.shields.io/badge/PL-2e7d32?style=flat-square" align="top"/> : programme linéaire · <img src="https://img.shields.io/badge/PLNE-1565c0?style=flat-square" align="top"/> : en nombres entiers · <img src="https://img.shields.io/badge/PLM-ef6c00?style=flat-square" align="top"/> : mixte

</div>

| | Module | Type | La question à laquelle il répond |
| :-: | ------ | :--: | -------------------------------- |
| <img src="https://api.iconify.design/lucide/map-pin.svg?color=%231565c0&width=16&height=16" width="16" height="16" align="top"/> | **M1 Localisation** | <img src="https://img.shields.io/badge/PLNE-1565c0?style=flat-square" align="top"/> | Quelles huileries ouvrir, et quelle zone envoie ses olives à quelle huilerie ? |
| <img src="https://api.iconify.design/lucide/shopping-basket.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> | **M2 Collecte** | <img src="https://img.shields.io/badge/PL-2e7d32?style=flat-square" align="top"/> | Combien de tonnes d'olives transporter de chaque zone vers chaque huilerie, chaque semaine ? |
| <img src="https://api.iconify.design/lucide/factory.svg?color=%23ef6c00&width=16&height=16" width="16" height="16" align="top"/> | **M3 Production** | <img src="https://img.shields.io/badge/PLM-ef6c00?style=flat-square" align="top"/> | Combien d'olives triturer chaque semaine, combien stocker, combien de lignes lancer ? |
| <img src="https://api.iconify.design/lucide/hard-hat.svg?color=%231565c0&width=16&height=16" width="16" height="16" align="top"/> | **M4 Personnel** | <img src="https://img.shields.io/badge/PLNE-1565c0?style=flat-square" align="top"/> | Combien de saisonniers et d'intérimaires embaucher chaque semaine ? |
| <img src="https://api.iconify.design/lucide/flask-conical.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> | **M5 Mélange** | <img src="https://img.shields.io/badge/PL-2e7d32?style=flat-square" align="top"/> | Comment mélanger les huiles pour obtenir extra vierge, vierge et vierge courante ? |
| <img src="https://api.iconify.design/lucide/package.svg?color=%23ef6c00&width=16&height=16" width="16" height="16" align="top"/> | **M6 Conditionnement** | <img src="https://img.shields.io/badge/PLM-ef6c00?style=flat-square" align="top"/> | Combien mettre en bouteilles, en bidons et en vrac, et quel format sur chaque ligne ? |
| <img src="https://api.iconify.design/lucide/globe.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> | **M7 Marchés** | <img src="https://img.shields.io/badge/PL-2e7d32?style=flat-square" align="top"/> | Combien vendre sur chaque marché, chaque semaine ? |
| <img src="https://api.iconify.design/lucide/anchor.svg?color=%231565c0&width=16&height=16" width="16" height="16" align="top"/> | **M8 Ports** | <img src="https://img.shields.io/badge/PLNE-1565c0?style=flat-square" align="top"/> | Par quel port et quelle route exporter vers chaque pays ? |
| <img src="https://api.iconify.design/lucide/truck.svg?color=%231565c0&width=16&height=16" width="16" height="16" align="top"/> | **M9 Tournées** | <img src="https://img.shields.io/badge/PLNE-1565c0?style=flat-square" align="top"/> | Quel trajet pour chaque camion qui livre les clients tunisiens ? |

> [!NOTE]
> <img src="https://api.iconify.design/lucide/book-open.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> **Source de vérité** : [`docs/ZitFlow_Document_Detaille.pdf`](docs/ZitFlow_Document_Detaille.pdf). Les décisions prises depuis sont listées en [section i)](#i-décisions-du-groupe-qui-complètent-le-pdf).

---

## b) Dates clés

```mermaid
gantt
    title Du samedi 5 au vendredi 11 décembre 2026
    dateFormat YYYY-MM-DD HH:mm
    axisFormat %d déc.
    tickInterval 1day

    section Démarrage
    Cloner + installer + lire A à D      :a1, 2026-12-05 00:00, 2026-12-05 23:00
    Test à la main réussi                :a2, 2026-12-06 00:00, 2026-12-06 23:00

    section Modules
    Coder son module                     :b1, 2026-12-06 00:00, 2026-12-07 23:00
    Gel du contrat                       :milestone, m1, 2026-12-07 12:00, 0d
    Chaîne complète                      :milestone, m2, 2026-12-07 23:00, 0d

    section Intégration
    Boucles + scénarios + carte + KPI    :c1, 2026-12-08 00:00, 2026-12-08 23:00
    TOUT EST PRÊT                        :crit, milestone, m3, 2026-12-08 23:00, 0d

    section Rendu
    Rapport + compte rendu assemblés     :d1, 2026-12-09 00:00, 2026-12-09 20:00
    Rendu                                :crit, milestone, m4, 2026-12-10 20:00, 0d
    Validation                           :milestone, m5, 2026-12-11 00:00, 0d
```

| | Date | Étape |
| :-: | ---- | ----- |
| <img src="https://api.iconify.design/lucide/rocket.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> | **sam 5 déc.** | Dépôt prêt, tout le monde a cloné et installé |
| <img src="https://api.iconify.design/lucide/flask-conical.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> | **dim 6, 23h** | Test à la main de chaque module réussi |
| <img src="https://api.iconify.design/lucide/snowflake.svg?color=%231565c0&width=16&height=16" width="16" height="16" align="top"/> | **lun 7, midi** | Gel du contrat de données (`common/contract.py`) |
| <img src="https://api.iconify.design/lucide/link.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> | **lun 7, 23h** | Chaîne complète qui tourne |
| <img src="https://api.iconify.design/lucide/siren.svg?color=%23d62728&width=16&height=16" width="16" height="16" align="top"/> | **MAR 8, 23h** | **TOUT EST PRÊT** |
| <img src="https://api.iconify.design/lucide/file-text.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> | mer 9, 20h | Rapport et compte rendu assemblés (marge et relecture) |
| <img src="https://api.iconify.design/lucide/package-check.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> | jeu 10, 20h | Rendu (un seul envoi pour le groupe) |
| <img src="https://api.iconify.design/lucide/graduation-cap.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> | ven 11 | Validation |

> [!IMPORTANT]
> <img src="https://api.iconify.design/lucide/snowflake.svg?color=%231565c0&width=16&height=16" width="16" height="16" align="top"/> **Lundi 7 à midi**, le contrat de données est gelé : plus aucun changement de colonnes après.<br/>
> <img src="https://api.iconify.design/lucide/siren.svg?color=%23d62728&width=16&height=16" width="16" height="16" align="top"/> **Mardi 8 à 23h**, tout doit être prêt. Mercredi, c'est la marge.

---

## c) Équipe

| Membre | Nom | Pseudo GitHub | Module | Type | Tâche commune |
| :----: | --- | ------------- | ------ | :--: | ------------- |
| 1 | Malek Gdara | [malek-gdara](https://github.com/malek-gdara) | <img src="https://api.iconify.design/lucide/map-pin.svg?color=%231565c0&width=16&height=16" width="16" height="16" align="top"/> M1 Localisation | <img src="https://img.shields.io/badge/PLNE-1565c0?style=flat-square" align="top"/> | <img src="https://api.iconify.design/lucide/monitor.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> Structure Streamlit + Import |
| 2 | Malek Jlassi | [malak458](https://github.com/malak458) | <img src="https://api.iconify.design/lucide/shopping-basket.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> M2 Collecte | <img src="https://img.shields.io/badge/PL-2e7d32?style=flat-square" align="top"/> | <img src="https://api.iconify.design/lucide/folder-open.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> Données + tableau des sources |
| 3 | Yassine Lajmi | [Yassine-Lajmi](https://github.com/Yassine-Lajmi) | <img src="https://api.iconify.design/lucide/factory.svg?color=%23ef6c00&width=16&height=16" width="16" height="16" align="top"/> M3 Production | <img src="https://img.shields.io/badge/PLM-ef6c00?style=flat-square" align="top"/> | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> Validateur + tests |
| 4 | Eya Ammari | [Ammarieyaaa](https://github.com/Ammarieyaaa) | <img src="https://api.iconify.design/lucide/hard-hat.svg?color=%231565c0&width=16&height=16" width="16" height="16" align="top"/> M4 Personnel | <img src="https://img.shields.io/badge/PLNE-1565c0?style=flat-square" align="top"/> | <img src="https://api.iconify.design/lucide/chart-column.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> Tableau de bord + export Excel |
| 5 | May Nefzi | [nefzimay](https://github.com/nefzimay) | <img src="https://api.iconify.design/lucide/flask-conical.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> M5 Mélange | <img src="https://img.shields.io/badge/PL-2e7d32?style=flat-square" align="top"/> | <img src="https://api.iconify.design/lucide/sliders-horizontal.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> Moteur de scénarios |
| 6 | Maram Saidani | [maram-saidani](https://github.com/maram-saidani) | <img src="https://api.iconify.design/lucide/package.svg?color=%23ef6c00&width=16&height=16" width="16" height="16" align="top"/> M6 Conditionnement | <img src="https://img.shields.io/badge/PLM-ef6c00?style=flat-square" align="top"/> | <img src="https://api.iconify.design/lucide/file-text.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> Rapport + compte rendu |
| 7 | Mohamed Ali Frifita | [MohamedAliFrifita](https://github.com/MohamedAliFrifita) | <img src="https://api.iconify.design/lucide/globe.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> M7 Marchés | <img src="https://img.shields.io/badge/PL-2e7d32?style=flat-square" align="top"/> | <img src="https://api.iconify.design/lucide/repeat.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> Orchestrateur + boucles |
| 8 | Mayssa Souihi | | <img src="https://api.iconify.design/lucide/anchor.svg?color=%231565c0&width=16&height=16" width="16" height="16" align="top"/> M8 Ports | <img src="https://img.shields.io/badge/PLNE-1565c0?style=flat-square" align="top"/> | <img src="https://api.iconify.design/lucide/map.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> Carte Folium |
| 9 | Raed Jani | [Raed-Jani](https://github.com/Raed-Jani) | <img src="https://api.iconify.design/lucide/truck.svg?color=%231565c0&width=16&height=16" width="16" height="16" align="top"/> M9 Tournées | <img src="https://img.shields.io/badge/PLNE-1565c0?style=flat-square" align="top"/> | <img src="https://api.iconify.design/lucide/git-branch.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> README, aide aux conflits de fusion, graphiques Plotly |

---

## d) Deadlines de chaque membre

| Membre | Livrable | Deadline |
| :----: | -------- | :------: |
| <img src="https://api.iconify.design/lucide/users.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> Tous | Cloner + installer + lire les parties A à D et sa fiche | sam 5, 23h |
| <img src="https://api.iconify.design/lucide/users.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> Tous | Test à la main de son module réussi | dim 6, 23h |
| <img src="https://api.iconify.design/lucide/users.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> Tous | Sa partie du rapport (modèle + limites) + son bloc du compte rendu (photo, nom, contribution) | **mar 8, 23h** |
| <img src="https://api.iconify.design/lucide/map-pin.svg?color=%231565c0&width=16&height=16" width="16" height="16" align="top"/> M1 | Structure Streamlit + modèle de page | dim 6, 23h |
| <img src="https://api.iconify.design/lucide/map-pin.svg?color=%231565c0&width=16&height=16" width="16" height="16" align="top"/> M1 | Module terminé (sortie + page) | lun 7, 14h |
| <img src="https://api.iconify.design/lucide/map-pin.svg?color=%231565c0&width=16&height=16" width="16" height="16" align="top"/> M1 | Page Import | lun 7, 23h |
| <img src="https://api.iconify.design/lucide/shopping-basket.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> M2 | Vérifier les données et les mocks (déjà générés) par rapport au PDF | sam 5, 23h |
| <img src="https://api.iconify.design/lucide/shopping-basket.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> M2 | Module terminé | lun 7, 16h |
| <img src="https://api.iconify.design/lucide/shopping-basket.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> M2 | Tableau sources et hypothèses | mar 8, 18h |
| <img src="https://api.iconify.design/lucide/factory.svg?color=%23ef6c00&width=16&height=16" width="16" height="16" align="top"/> M3 | Module terminé | lun 7, 18h |
| <img src="https://api.iconify.design/lucide/factory.svg?color=%23ef6c00&width=16&height=16" width="16" height="16" align="top"/> M3 | Validateur complet + 9 tests pytest | mar 8, 18h |
| <img src="https://api.iconify.design/lucide/hard-hat.svg?color=%231565c0&width=16&height=16" width="16" height="16" align="top"/> M4 | Module terminé | lun 7, 20h |
| <img src="https://api.iconify.design/lucide/hard-hat.svg?color=%231565c0&width=16&height=16" width="16" height="16" align="top"/> M4 | Tableau de bord + export Excel | mar 8, 18h |
| <img src="https://api.iconify.design/lucide/flask-conical.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> M5 | Module terminé | lun 7, 20h |
| <img src="https://api.iconify.design/lucide/flask-conical.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> M5 | Moteur de scénarios | mar 8, 14h |
| <img src="https://api.iconify.design/lucide/flask-conical.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> M5 | 8 scénarios lancés | **mar 8, 23h** |
| <img src="https://api.iconify.design/lucide/package.svg?color=%23ef6c00&width=16&height=16" width="16" height="16" align="top"/> M6 | Gabarit du rapport + schéma d'architecture | dim 6, 23h |
| <img src="https://api.iconify.design/lucide/package.svg?color=%23ef6c00&width=16&height=16" width="16" height="16" align="top"/> M6 | Module terminé | lun 7, 22h |
| <img src="https://api.iconify.design/lucide/package.svg?color=%23ef6c00&width=16&height=16" width="16" height="16" align="top"/> M6 | Rapport + compte rendu assemblés | mer 9, 20h |
| <img src="https://api.iconify.design/lucide/globe.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> M7 | Module terminé | lun 7, 22h |
| <img src="https://api.iconify.design/lucide/globe.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> M7 | Orchestrateur v1 (chaîne complète) | lun 7, 23h |
| <img src="https://api.iconify.design/lucide/globe.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> M7 | Boucles 1 et 2 (aidé par le membre 8) | mar 8, 18h |
| <img src="https://api.iconify.design/lucide/anchor.svg?color=%231565c0&width=16&height=16" width="16" height="16" align="top"/> M8 | Carte Folium (avec les mocks) | lun 7, 23h |
| <img src="https://api.iconify.design/lucide/anchor.svg?color=%231565c0&width=16&height=16" width="16" height="16" align="top"/> M8 | Module terminé | mar 8, 12h |
| <img src="https://api.iconify.design/lucide/truck.svg?color=%231565c0&width=16&height=16" width="16" height="16" align="top"/> M9 | Aide à la résolution des conflits de fusion | en continu |
| <img src="https://api.iconify.design/lucide/truck.svg?color=%231565c0&width=16&height=16" width="16" height="16" align="top"/> M9 | Module terminé | mar 8, 12h |
| <img src="https://api.iconify.design/lucide/truck.svg?color=%231565c0&width=16&height=16" width="16" height="16" align="top"/> M9 | README final + graphiques | **mar 8, 23h** |

---

## e) Tableau d'avancement

| Membre | <img src="https://api.iconify.design/lucide/book-open.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> Lecture + install<br/><sub>sam 5</sub> | <img src="https://api.iconify.design/lucide/flask-conical.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> Test à la main<br/><sub>dim 6</sub> | <img src="https://api.iconify.design/lucide/file-text.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> Rapport + CR<br/><sub>mar 8</sub> | Livrable 1 | Livrable 2 | Livrable 3 |
| :----: | :-: | :-: | :-: | ---------- | ---------- | ---------- |
| 1 | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> | <img src="https://api.iconify.design/lucide/circle.svg?color=%239e9e9e&width=16&height=16" width="16" height="16" align="top"/> | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> Structure Streamlit (dim 6) | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> Module M1 (lun 7, 14h) | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> Page Import (lun 7, 23h) |
| 2 | <img src="https://api.iconify.design/lucide/circle.svg?color=%239e9e9e&width=16&height=16" width="16" height="16" align="top"/> | <img src="https://api.iconify.design/lucide/circle.svg?color=%239e9e9e&width=16&height=16" width="16" height="16" align="top"/> | <img src="https://api.iconify.design/lucide/circle.svg?color=%239e9e9e&width=16&height=16" width="16" height="16" align="top"/> | <img src="https://api.iconify.design/lucide/circle.svg?color=%239e9e9e&width=16&height=16" width="16" height="16" align="top"/> Données et mocks vérifiés (sam 5) | <img src="https://api.iconify.design/lucide/circle.svg?color=%239e9e9e&width=16&height=16" width="16" height="16" align="top"/> Module M2 (lun 7, 16h) | <img src="https://api.iconify.design/lucide/circle.svg?color=%239e9e9e&width=16&height=16" width="16" height="16" align="top"/> Sources et hypothèses (mar 8, 18h) |
| 3 | <img src="https://api.iconify.design/lucide/circle.svg?color=%239e9e9e&width=16&height=16" width="16" height="16" align="top"/> | <img src="https://api.iconify.design/lucide/circle.svg?color=%239e9e9e&width=16&height=16" width="16" height="16" align="top"/> | <img src="https://api.iconify.design/lucide/circle.svg?color=%239e9e9e&width=16&height=16" width="16" height="16" align="top"/> | <img src="https://api.iconify.design/lucide/circle.svg?color=%239e9e9e&width=16&height=16" width="16" height="16" align="top"/> Module M3 (lun 7, 18h) | <img src="https://api.iconify.design/lucide/circle.svg?color=%239e9e9e&width=16&height=16" width="16" height="16" align="top"/> Validateur + 9 tests (mar 8, 18h) | |
| 4 | <img src="https://api.iconify.design/lucide/circle.svg?color=%239e9e9e&width=16&height=16" width="16" height="16" align="top"/> | <img src="https://api.iconify.design/lucide/circle.svg?color=%239e9e9e&width=16&height=16" width="16" height="16" align="top"/> | <img src="https://api.iconify.design/lucide/circle.svg?color=%239e9e9e&width=16&height=16" width="16" height="16" align="top"/> | <img src="https://api.iconify.design/lucide/circle.svg?color=%239e9e9e&width=16&height=16" width="16" height="16" align="top"/> Module M4 (lun 7, 20h) | <img src="https://api.iconify.design/lucide/circle.svg?color=%239e9e9e&width=16&height=16" width="16" height="16" align="top"/> Tableau de bord + Excel (mar 8, 18h) | |
| 5 | <img src="https://api.iconify.design/lucide/circle.svg?color=%239e9e9e&width=16&height=16" width="16" height="16" align="top"/> | <img src="https://api.iconify.design/lucide/circle.svg?color=%239e9e9e&width=16&height=16" width="16" height="16" align="top"/> | <img src="https://api.iconify.design/lucide/circle.svg?color=%239e9e9e&width=16&height=16" width="16" height="16" align="top"/> | <img src="https://api.iconify.design/lucide/circle.svg?color=%239e9e9e&width=16&height=16" width="16" height="16" align="top"/> Module M5 (lun 7, 20h) | <img src="https://api.iconify.design/lucide/circle.svg?color=%239e9e9e&width=16&height=16" width="16" height="16" align="top"/> Moteur de scénarios (mar 8, 14h) | <img src="https://api.iconify.design/lucide/circle.svg?color=%239e9e9e&width=16&height=16" width="16" height="16" align="top"/> 8 scénarios lancés (mar 8, 23h) |
| 6 | <img src="https://api.iconify.design/lucide/circle.svg?color=%239e9e9e&width=16&height=16" width="16" height="16" align="top"/> | <img src="https://api.iconify.design/lucide/circle.svg?color=%239e9e9e&width=16&height=16" width="16" height="16" align="top"/> | <img src="https://api.iconify.design/lucide/circle.svg?color=%239e9e9e&width=16&height=16" width="16" height="16" align="top"/> | <img src="https://api.iconify.design/lucide/circle.svg?color=%239e9e9e&width=16&height=16" width="16" height="16" align="top"/> Gabarit rapport + schéma (dim 6) | <img src="https://api.iconify.design/lucide/circle.svg?color=%239e9e9e&width=16&height=16" width="16" height="16" align="top"/> Module M6 (lun 7, 22h) | <img src="https://api.iconify.design/lucide/circle.svg?color=%239e9e9e&width=16&height=16" width="16" height="16" align="top"/> Rapport + CR assemblés (mer 9, 20h) |
| 7 | <img src="https://api.iconify.design/lucide/circle.svg?color=%239e9e9e&width=16&height=16" width="16" height="16" align="top"/> | <img src="https://api.iconify.design/lucide/circle.svg?color=%239e9e9e&width=16&height=16" width="16" height="16" align="top"/> | <img src="https://api.iconify.design/lucide/circle.svg?color=%239e9e9e&width=16&height=16" width="16" height="16" align="top"/> | <img src="https://api.iconify.design/lucide/circle.svg?color=%239e9e9e&width=16&height=16" width="16" height="16" align="top"/> Module M7 (lun 7, 22h) | <img src="https://api.iconify.design/lucide/circle.svg?color=%239e9e9e&width=16&height=16" width="16" height="16" align="top"/> Orchestrateur v1 (lun 7, 23h) | <img src="https://api.iconify.design/lucide/circle.svg?color=%239e9e9e&width=16&height=16" width="16" height="16" align="top"/> Boucles 1 et 2 (mar 8, 18h) |
| 8 | <img src="https://api.iconify.design/lucide/circle.svg?color=%239e9e9e&width=16&height=16" width="16" height="16" align="top"/> | <img src="https://api.iconify.design/lucide/circle.svg?color=%239e9e9e&width=16&height=16" width="16" height="16" align="top"/> | <img src="https://api.iconify.design/lucide/circle.svg?color=%239e9e9e&width=16&height=16" width="16" height="16" align="top"/> | <img src="https://api.iconify.design/lucide/circle.svg?color=%239e9e9e&width=16&height=16" width="16" height="16" align="top"/> Carte Folium (lun 7, 23h) | <img src="https://api.iconify.design/lucide/circle.svg?color=%239e9e9e&width=16&height=16" width="16" height="16" align="top"/> Module M8 (mar 8, 12h) | |
| 9 | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> | <img src="https://api.iconify.design/lucide/circle.svg?color=%239e9e9e&width=16&height=16" width="16" height="16" align="top"/> | <img src="https://api.iconify.design/lucide/circle.svg?color=%239e9e9e&width=16&height=16" width="16" height="16" align="top"/> Aide aux conflits de fusion (en continu) | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> Module M9 (mar 8, 12h) | <img src="https://api.iconify.design/lucide/circle.svg?color=%239e9e9e&width=16&height=16" width="16" height="16" align="top"/> README final + graphiques (mar 8, 23h) |

<div align="center">

<img src="https://api.iconify.design/lucide/circle.svg?color=%239e9e9e&width=16&height=16" width="16" height="16" align="top"/> **à faire** &nbsp;·&nbsp; <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> **fini** &nbsp;·&nbsp; <img src="https://api.iconify.design/lucide/circle-alert.svg?color=%23d62728&width=16&height=16" width="16" height="16" align="top"/> **en retard**

</div>

> [!TIP]
> <img src="https://api.iconify.design/lucide/pen-line.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> **Règle : mettre à jour sa ligne à chaque Pull Request, avec la commande ci-dessous.** Ne jamais modifier le tableau à la main : la commande ne change que la bonne case.

```bash
python tools/avancement.py <membre> <livrable> <a_faire|fini|retard>
python tools/avancement.py 4 test fini        # exemple : le membre 4 a réussi son test à la main
python tools/avancement.py --liste            # affiche tous les identifiants
```

| Membre | Identifiants des livrables (dans l'ordre des colonnes) |
| :----: | ------------------------------------------------------ |
| Tous | `lecture` · `test` · `rapport` |
| 1 | `streamlit` · `module` · `import` |
| 2 | `donnees` · `module` · `sources` |
| 3 | `module` · `validateur` |
| 4 | `module` · `tableau` |
| 5 | `module` · `moteur` · `scenarios` |
| 6 | `gabarit` · `module` · `assemblage` |
| 7 | `module` · `orchestrateur` · `boucles` |
| 8 | `carte` · `module` |
| 9 | `conflits` · `module` · `readme` |

---

## f) Rituels

<div align="center">

| <img src="https://api.iconify.design/lucide/git-pull-request.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> Pull Request | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> Fusion | <img src="https://api.iconify.design/lucide/git-compare.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> Conflit | <img src="https://api.iconify.design/lucide/clock.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> Point du soir |
| :-------------: | :-------: | :--------: | :--------------: |
| **dès que c'est prêt** | **par son auteur, dès que la CI est verte** | **le membre 9 aide** | **21h · 15 min** |
| pousser son travail au moins chaque soir | `gh pr merge --squash --delete-branch`, sans attendre | quand une fusion est bloquée | Meet ou WhatsApp : ce que j'ai fini · ce que je fais demain · ce qui me bloque |

</div>

---

## g) Installation et commandes

> <img src="https://api.iconify.design/lucide/code.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> Python **3.11 ou plus**.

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
| <img src="https://api.iconify.design/lucide/folder-open.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> | Générer les données de référence (CSV + `data/zitflow.sqlite`) | `python data/make_data.py` |
| <img src="https://api.iconify.design/lucide/link.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> | Lancer toute la chaîne M1 → M9 | `python -m orchestrator.run_all reference` |
| <img src="https://api.iconify.design/lucide/calculator.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> | Lancer un seul module | `python -m modules.m5_melange.optimizer` |
| <img src="https://api.iconify.design/lucide/monitor.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> | Ouvrir l'application | `streamlit run app/app.py` |
| <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> | Vérifier le contrat de données | `python tools/validate_contract.py reference` |
| <img src="https://api.iconify.design/lucide/flask-conical.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> | Lancer les tests | `pytest` (ou `pytest modules/m5_melange` pour un module) |
| <img src="https://api.iconify.design/lucide/drama.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> | Regénérer les mocks | `python tools/make_mocks.py` |
| <img src="https://api.iconify.design/lucide/list-checks.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> | Cocher un livrable dans le tableau d'avancement | `python tools/avancement.py 4 test fini` |

> [!TIP]
> <img src="https://api.iconify.design/lucide/drama.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> **Mode mock** : tant qu'un module lève `NotImplementedError`, l'orchestrateur copie ses fichiers factices depuis `mocks/` et affiche le statut **mock**. La chaîne et l'application tournent dès le premier jour, sans attendre personne.

> [!NOTE]
> <img src="https://api.iconify.design/lucide/key-round.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> **Licence Gurobi (partie B7)** : la version pip de gurobipy contient une licence limitée à 2 000 variables et 2 000 contraintes, et tous nos modèles passent dessous (M8, le plus gros, ≈ 1 290 variables). Pour aller plus loin, chacun peut obtenir gratuitement la licence académique « Named-User » : créer un compte académique sur gurobi.com, se connecter au réseau de l'INSAT, cliquer sur « Generate now » dans le portail, puis lancer la commande `grbgetkey` affichée. Ne jamais commiter de fichier `.lic`.

> [!TIP]
> <img src="https://api.iconify.design/lucide/bot.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> **Avec Claude Code** : ouvrir Claude Code à la racine du dépôt. Il lit automatiquement [`CLAUDE.md`](CLAUDE.md) (règles du projet). Lui demander de lire la fiche de son module : `modules/mX_nom/README.md`.

---

## h) Règles Git (partie B6)

> [!CAUTION]
> <img src="https://api.iconify.design/lucide/ban.svg?color=%23d62728&width=16&height=16" width="16" height="16" align="top"/> **Jamais de push direct sur `main`.** Tout passe par une Pull Request, et la CI (données, chaîne, validateur, pytest) doit être verte. `main` est protégée : GitHub refuse les push directs.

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

- <img src="https://api.iconify.design/lucide/git-branch.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> Une branche par membre : **`prenom-mX`**.
- <img src="https://api.iconify.design/lucide/folder.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> Chacun ne modifie que **son dossier** `modules/mX_*/`, **sa page** `app/pages/` et les fichiers de **sa tâche commune**. Pour un fichier partagé (`common/`, `data/`, `mocks/`, le contrat), ouvrir une issue et prévenir le groupe.
- <img src="https://api.iconify.design/lucide/pen-line.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> Messages de commit clairs : « M5 : ajout contrainte d'acidité », pas « update ».
- <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> **Dès que la CI est verte, chacun fusionne lui-même sa Pull Request** (`gh pr merge --squash --delete-branch`), sans attendre le soir.
- <img src="https://api.iconify.design/lucide/git-compare.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> Si une fusion est bloquée par un conflit, le **membre 9 aide à le résoudre**.
- <img src="https://api.iconify.design/lucide/clock.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> Pousser son travail au moins chaque soir.

---

## i) Décisions du groupe qui complètent le PDF

> [!IMPORTANT]
> Ces décisions passent **avant** le PDF quand ils diffèrent.

**1. Signature des modules** : `run(scenario="reference", params=None) -> dict`. Elle **remplace** la signature `run(data_dir, inputs_dir, out_dir, params)` de la partie B4. Le modèle est dans `resoudre(donnees, params)`, que les tests à la main appellent directement.

**2. Paramètres complétés depuis les parties E et B4** : ils sont ajoutés à `data/parametres.json`, après les valeurs de la partie C3.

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

**3. Prix de vente** : la colonne prix de `marches.csv` est retirée. `data/prix_marches.csv` (id_marche, id_format, prix_dt_t) ne contient que les prix conditionnés : TN BT 13 500, TN BD 12 500, FR BT 16 500, US BT 17 000, CN BT 17 500. Pour le vrac (IT, ES), il n'y a pas de ligne : le prix est `prix_vrac_dt_t` du produit (`produits.csv`). On utilise toujours `common.io.prix_vente(id_produit, id_format, id_marche)`.

**4. Colonnes des fichiers que le PDF ne détaille pas**

<details>
<summary><img src="https://api.iconify.design/lucide/list.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> Voir les colonnes</summary>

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

**5. Organisation des sorties** : `outputs/<scenario>/<mX_nom>/` (CSV + `metrics.json`). Les mocks suivent la même organisation, dans `mocks/<mX_nom>/`. Un mock a le statut `"mock"`, que le validateur accepte avec un avertissement.

**6. Mocks** : ils sont complets sur 6 semaines pour les fichiers qui alimentent un autre module (collecte, production, personnel, mélange, produits_finis, conditionnement, ventes) et cohérents avec les résultats de référence de la partie E. Les autres en ont 5 à 15 lignes, sauf `huileries_ouvertes.csv`, qui en a 4, comme dans la référence.

**7.** `data/zitflow.sqlite` est regénéré par `make_data.py` et n'est pas commité.

**8. Fusion des Pull Requests** : chacun fusionne sa propre Pull Request dès que la CI est verte. Le membre 9 ne fusionne plus les branches des autres : il aide à résoudre les conflits de fusion (remplace la règle de la partie B6).

**9. Taille du groupe** : Groupe de 9 validé par l'enseignante ; le plan B de la partie J3 du PDF ne s'applique pas.

---

## j) Scénarios (partie H)

> [!NOTE]
> <img src="https://api.iconify.design/lucide/sliders-horizontal.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> Moteur de scénarios : **membre 5** (`orchestrator/scenarios.json` + page Scénarios). Chaque scénario est comparé au scénario de référence avec les mêmes KPI.

| Scénario | Modification exacte | Modules touchés |
| -------- | ------------------- | --------------- |
| S0 Référence | Aucune | Tous |
| S1 Sécheresse | `prevision_olives_t` × 0,7 | M1 → M9, boucle 1 |
| S2 Récolte record | `prevision_olives_t` × 1,4 et budget 1 100 000 DT (sinon M1 est infaisable) | M1, M2, M3 |
| S3 Panne à Sfax | S01 interdit (y = 0) | M1, M2, M3 |
| S4 Carburant +20 % | `cout_tkm_olives` × 1,2, `cout_tkm_huile` × 1,2 **et** `cout_km_camion` × 1,2 | M1, M2, M5, M8, M9 |
| S5 Boom de l'export | demande IT, ES, FR, US, CN × 1,25 | M6, M7, M8 |
| S6 Manque de main-d'œuvre | `pool_saisonniers` 30 → 5 et `interim_max` 6 → 3 | M4, M3, boucle 2 |
| S7 Norme plus stricte | acidité max EV 0,8 → 0,6 % | M5, M6, M7 |
| S8 2e ligne d'embouteillage | capacité LC1 120 → 200 t/semaine | M6, M7 |

> [!IMPORTANT]
> **Décision du groupe pour S4** : la hausse de 20 % s'applique aux **trois** coûts de transport : `cout_tkm_olives` (M1, M2), `cout_tkm_huile` (M5, M8) et `cout_km_camion` (M9).

---

## <img src="https://api.iconify.design/lucide/folder-tree.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> Structure du dépôt

```
zitflow/
├── common/         contrat de données (contract.py) et entrées/sorties (io.py)   · partagé
├── data/           make_data.py, parametres.json, CSV de référence                · membre 2
├── mocks/          faux fichiers de sortie, un dossier par module                 · membre 2
├── modules/        m1_localisation … m9_tournees : optimizer.py, README.md (fiche), tests/
├── orchestrator/   run_all.py (chaîne + boucles)                                  · membre 7
├── tools/          validate_contract.py (membre 3), make_mocks.py, avancement.py
├── app/            app.py (accueil), page_modele.py, pages/ (modules, Import, Carte, Scénarios, Tableau de bord)
├── tests/          tests communs (données, contrat, mocks, orchestrateur, application)
├── report/         rapport, compte rendu, captures, photos                        · membre 6
└── docs/           document de travail détaillé (PDF)
```

---

## <img src="https://api.iconify.design/lucide/trending-up.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> Mesures et résultats

> [!NOTE]
> Les résultats de chaque module seront ajoutés ici quand les modèles tourneront (membre 9). Pour l'instant, toute la chaîne tourne en mode **mock**.

---

<div align="center">

<img src="https://api.iconify.design/game-icons/olive.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> **ZitFlow** · Projet de Recherche Opérationnelle · GL3 · INSAT · 2026

<sub>Fait avec Python, gurobipy et beaucoup d'huile d'olive</sub>

</div>
