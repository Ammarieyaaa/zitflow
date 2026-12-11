<div align="center">

<img src="https://api.iconify.design/game-icons/olive.svg?color=%236b8e23&width=84&height=84" width="84" height="84"/>

# ZitFlow

### De l'oliveraie au client

*Chaîne de 9 modèles d'optimisation enchaînés pour piloter la filière huile d'olive tunisienne*

<br/>

<img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.11+"/>
<img src="https://img.shields.io/badge/Gurobi-gurobipy-EE3524?style=for-the-badge" alt="Gurobi"/>
<img src="https://img.shields.io/badge/Streamlit-app-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white" alt="Streamlit"/>
<img src="https://img.shields.io/badge/Folium-carte-199900?style=for-the-badge&logo=leaflet&logoColor=white" alt="Folium"/>
<img src="https://img.shields.io/badge/Plotly-graphiques-3F4F75?style=for-the-badge&logo=plotly&logoColor=white" alt="Plotly"/>

<img src="https://github.com/Ammarieyaaa/zitflow/actions/workflows/ci.yml/badge.svg" alt="CI"/>
<img src="https://img.shields.io/badge/modules-3%20PL%20·%204%20PLNE%20·%202%20PLM-6a1b9a" alt="Modules"/>

<br/>

**Projet de Recherche Opérationnelle · GL3 · INSAT · Campagne oléicole 2026/2027**

[<img src="https://img.shields.io/badge/Rapport-PDF-6b8e23?style=for-the-badge&logo=adobeacrobatreader&logoColor=white" alt="Rapport (PDF)"/>](docs/ZitFlow_Rapport_groupe%204.pdf)
[<img src="https://img.shields.io/badge/Compte%20rendu-PDF-2e7d32?style=for-the-badge&logo=adobeacrobatreader&logoColor=white" alt="Compte rendu (PDF)"/>](docs/ZitFlow_Compte_renduuu_groupe4.pdf)

[<img src="https://api.iconify.design/game-icons/olive.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> Présentation](#-zitflow-en-5-lignes) ·
[<img src="https://api.iconify.design/lucide/book-open.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> Documentation](#documentation-du-projet) ·
[<img src="https://api.iconify.design/lucide/rocket.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> Installation & Exécution](#-installation-et-reproduction-des-résultats) ·
[<img src="https://api.iconify.design/lucide/calculator.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> Modules M1–M9](#-description-des-modules-m1-à-m9) ·
[<img src="https://api.iconify.design/lucide/sliders-horizontal.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> Scénarios](#-analyse-de-scénarios-s0-à-s8) ·
[<img src="https://api.iconify.design/lucide/folder-tree.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> Architecture](#-structure-du-dépôt) ·
[<img src="https://api.iconify.design/lucide/users.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> Équipe](#-équipe)

</div>

---

## ZitFlow en 5 lignes

> <img src="https://api.iconify.design/game-icons/olive.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> ZitFlow est une suite d'aide à la décision en **Python + gurobipy** pour la filière huile d'olive en Tunisie.<br/>
> <img src="https://api.iconify.design/lucide/globe.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> Un groupe oléicole (fictif, construit sur des chiffres réels) collecte les olives de **12 gouvernorats** pendant les **6 semaines** de pointe de la campagne 2026/2027.<br/>
> <img src="https://api.iconify.design/lucide/calculator.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> **9 modèles d'optimisation enchaînés** (PL, PLNE, PLM) décident où triturer, comment transporter, produire, embaucher, mélanger, conditionner, vendre, exporter et livrer.<br/>
> <img src="https://api.iconify.design/lucide/repeat.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> Un **orchestrateur** (`orchestrator/run_all.py`) lance la chaîne et gère **2 boucles de rétroaction** (Boucle 1 : M7 → M1 budget +10 % ; Boucle 2 : M4 → M3 réduction de `lignes_max`).<br/>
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

---

## Documentation du projet

> [!IMPORTANT]
> <img src="https://api.iconify.design/lucide/book-open.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> **Les deux documents à lire en priorité** se trouvent dans le dossier [`docs/`](docs/). Cliquez sur un nom pour ouvrir le PDF.

| | Document | Contenu | Fichier |
| :-: | -------- | ------- | ------- |
| <img src="https://api.iconify.design/lucide/file-text.svg?color=%236b8e23&width=24&height=24" width="24" height="24"/> | **[Rapport d'optimisation](docs/ZitFlow_Rapport_groupe%204.pdf)** | Le rapport d'optimisation détaillé | [`docs/ZitFlow_Rapport_groupe 4.pdf`](docs/ZitFlow_Rapport_groupe%204.pdf) |
| <img src="https://api.iconify.design/lucide/clipboard-list.svg?color=%232e7d32&width=24&height=24" width="24" height="24"/> | **[Compte rendu du projet](docs/ZitFlow_Compte_renduuu_groupe4.pdf)** | Le compte rendu du projet | [`docs/ZitFlow_Compte_renduuu_groupe4.pdf`](docs/ZitFlow_Compte_renduuu_groupe4.pdf) |

<div align="center">

[<img src="https://img.shields.io/badge/Ouvrir%20le%20rapport-PDF-6b8e23?style=for-the-badge&logo=adobeacrobatreader&logoColor=white" alt="Ouvrir le rapport (PDF)"/>](docs/ZitFlow_Rapport_groupe%204.pdf)
[<img src="https://img.shields.io/badge/Ouvrir%20le%20compte%20rendu-PDF-2e7d32?style=for-the-badge&logo=adobeacrobatreader&logoColor=white" alt="Ouvrir le compte rendu (PDF)"/>](docs/ZitFlow_Compte_renduuu_groupe4.pdf)

</div>

---

## Installation et reproduction des résultats

### 1. Prérequis
- **Python 3.11+**
- **Gurobi (`gurobipy`)** : la licence restreinte fournie par `pip` (limitée à 2 000 variables et 2 000 contraintes) suffit pour exécuter tous les modules du projet (M8, le modèle le plus volumineux, comporte 1 290 variables et 498 contraintes). Pour lever cette limite, une licence académique Gurobi peut être activée via `grbgetkey`.

### 2. Installation de l'environnement

```bash
git clone https://github.com/Ammarieyaaa/zitflow.git
cd zitflow
python -m venv .venv

# Activation de l'environnement virtuel :
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # macOS / Linux

pip install -r requirements.txt
```

### 3. Étapes pour reproduire les résultats de référence

Exécuter les commandes suivantes depuis la racine du dépôt :

```bash
# 1. Générer les fichiers CSV de référence et la base data/zitflow.sqlite
python data/make_data.py

# 2. Exécuter l'ensemble de la chaîne M1 -> M9 (avec gestion des boucles 1 et 2)
python -m orchestrator.run_all reference

# 3. Vérifier l'intégrité du contrat de données et la cohérence inter-modules
python tools/validate_contract.py reference

# 4. Lancer la suite de tests unitaires et d'intégration
pytest
```

Les sorties (fichiers CSV et métriques `metrics.json`) sont enregistrées dans `outputs/reference/<mX_nom>/`.

### 4. Commandes complémentaires

| Action | Commande |
| --- | --- |
| Lancer un module individuel (ex. M5 ou M9) | `python -m modules.m5_melange.optimizer` |
| Tester un seul module avec `pytest` | `pytest modules/m9_tournees` |
| Ouvrir l'application interactive Streamlit | `streamlit run app/app.py` |
| Regénérer les fichiers mocks | `python tools/make_mocks.py` |

> **Application Streamlit (`app/app.py`)** : permet de visualiser les KPI de chaque module, explorer les cartes interactives Folium et graphiques Plotly, modifier les paramètres à la volée, exécuter et comparer les **8 scénarios (S0–S8)** et exporter les résultats vers Excel.

---

## Description des modules (M1 à M9)

### Tableau récapitulatif (scénario de référence)

| Module | Type | Responsable | Taille du modèle | Temps | Résultat clé (référence) |
| :--- | :---: | :--- | :---: | :---: | :--- |
| **M1 – Localisation des huileries** | `PLNE` | Malek Gdara | 104 var. · 142 contr. | 0,26 s | 4 huileries ouvertes · **809 546 DT** |
| **M2 – Collecte des olives** | `PL` | Malek Jlassi | 360 var. · 96 contr. | 0,09 s | Optimisation flux hebdomadaires · **603 255 DT** |
| **M3 – Planification de la production** | `PLM` | Yassine Lajmi | 120 var. · 76 contr. | 0,07 s | 3 058 t d'huile · coût net **-31 262 849 DT** |
| **M4 – Planning du personnel** | `PLNE` | Eya Ammari | 72 var. · 72 contr. | 0,03 s | 312 saisonniers-sem. · **46 597,82 DT** |
| **M5 – Mélange des huiles** | `PL` | May Nefzi | 216 var. · 90 contr. | 0,03 s | 83,33 % Extra Vierge · valeur **35 612 843,56 DT** |
| **M6 – Conditionnement** | `PLM` | Maram Saidani | 66 var. · 48 contr. | 0,02 s | 720 t BT, 150 t BD, 2 183 t VR · **1 852 902 DT** |
| **M7 – Allocation aux marchés** | `PL` | Mohamed Ali Frifita | 114 var. · 96 contr. | 0,03 s | 2 763 t vendues · marge **35 995 931 DT** |
| **M8 – Ports et chemins d'export** | `PLNE` | Mayssa Souihi | 1 290 var. · 498 contr. | 0,22 s | 2 612,5 t exportées · **393 580 DT** |
| **M9 – Tournées de livraison** | `PLNE` | Raed Jani | 525 var. · 621 contr./sem. | 1,54 s | 5 616 km sur 6 sem. · **6 739 DT** |

---

### M1 – Localisation des huileries (`PLNE`)
- **Objectif** : Sélectionner les huileries à ouvrir parmi 8 sites candidats et rattacher chacune des 12 zones de production à une unique huilerie (*single-sourcing*) pour la campagne de 42 jours, en minimisant la somme des coûts fixes d'ouverture (CAPEX) et du transport des olives (OPEX).
- **Contraintes clés** : Affectation unique par zone, cohérence d'ouverture, capacité saisonnière des sites, budget maximal d'ouverture (`B = 800 000 DT`) et distance maximale de fraîcheur (`D_max = 250 km`).
- **Résultats** : Ouvre 4 huileries — **Sfax (S01)**, **Sidi Bouzid (S02)**, **Kairouan (S03)** et **Nabeul (S07)** — pour un coût total de **809 546 DT** (740 000 DT de coûts fixes et 69 546 DT de transport), avec Kairouan sollicitée à 99,5 %.

### M2 – Collecte des olives (`PL`)
- **Objectif** : Déterminer chaque semaine les tonnages d'olives à transporter de chaque zone vers les huileries ouvertes par M1 afin de minimiser le coût de transport (0,12 DT/t·km, distance de Haversine × 1,3) et les pénalités sur les olives non collectées (2 000 DT/t).
- **Contraintes clés** : Bilan de récolte hebdomadaire (`collecté + perdu = récolte`), capacité hebdomadaire des huileries (`7 × Cap_s`) et interdiction des trajets > 250 km.
- **Résultats** : Optimise les flux hebdomadaires en quelques centièmes de seconde ; les pertes n'apparaissent que lors des pics de récolte lorsque la capacité hebdomadaire des huileries ouvertes est saturée.

### M3 – Planification de la production (`PLM`)
- **Objectif** : Décider, par huilerie et par semaine, le tonnage d'olives à triturer fraîches (`P0`), à stocker pour la semaine suivante (`S`, puis `P1`), et le nombre entier de lignes de trituration à lancer (`w_st`). Minimise le coût net de production (lancement 6 000 DT/ligne, trituration 45 DT/t, stockage 15 DT/t, pénalité de non-traitement) diminué de la valeur brute de l'huile produite (rendement ρ = 0,20).
- **Contraintes clés** : Bilan des olives, report de stock sur une semaine, stock final nul en semaine 6, capacité des lignes lancées et plafond de lignes disponibles `W_st` (ajusté par M4 via la boucle 2).
- **Résultats** : Produit **3 058 t d'huile** (dont 1 682 t de qualité Q1) avec **46 lignes-semaines** lancées et un coût net optimal de **-31 262 849 DT** (activité fortement rentable). Aucun stockage n'est utilisé dans le scénario nominal car les olives fraîches offrent une meilleure part de Q1 (55 % contre 25 %).

### M4 – Planning du personnel (`PLNE`)
- **Objectif** : Déterminer le nombre entier de saisonniers (`h_st`, SMAG 21,336 DT/j) et d'intérimaires (`i_st`, 35 DT/j) à embaucher par huilerie et par semaine pour couvrir les 12 postes journaliers requis par ligne lancée dans M3, en minimisant la masse salariale et les pénalités de postes vacants (5 000 DT/poste).
- **Contraintes clés** : Couverture des besoins (`Perm + h_st + i_st + e_st ≥ 12 × L_st` avec 10 permanents par site), plafond de candidats saisonniers (`Pool = 30`) et d'intérimaires (`I_max = 6`).
- **Résultats** : Tous les postes sont couverts sans recourir aux intérimaires ni laisser de poste vide (**312 saisonniers-semaines**, coût salarial de **46 597,82 DT**). En cas de pénurie de main-d'œuvre (scénario S6), M4 calcule `lignes_max` et déclenche la **boucle 2** vers M3.

### M5 – Mélange des huiles (`PL`)
- **Objectif** : Assembler les trois qualités d'huile produites par M3 (`Q1` à 0,4 %, `Q2` à 1,2 %, `Q3` à 2,8 % d'acidité) en trois produits finis — Extra Vierge (`EV`, max 0,8 %), Vierge (`V`, max 2,0 %) et Vierge Courante (`VC`, max 3,3 %) — à l'usine de Sousse (S04), afin de maximiser le chiffre d'affaires vrac net du transport depuis les huileries (0,15 DT/t·km).
- **Contraintes clés** : Disponibilité de chaque qualité par huilerie et par semaine, et respect de l'acidité moyenne maximale de chaque produit fini.
- **Résultats** : Valorise 100 % de l'huile disponible pour une valeur nette de **35 612 843,56 DT** (**2 548,02 t d'EV** soit 83,33 %, **509,60 t de V** soit 16,67 %, et 0 t de VC), en saturant les seuils d'acidité de l'EV et de la V.

### M6 – Conditionnement (`PLM`)
- **Objectif** : Répartir chaque semaine les produits finis issus de M5 entre bouteilles 1 L (`BT`), bidons 5 L (`BD`) et vrac (`VR`), et affecter le réglage des deux lignes de l'usine de Sousse (`LC1` : BT/BD à 120 t/sem. ; `LC2` : BD à 150 t/sem.). Minimise les coûts d'emballage, de réglage (1 500 DT) et les pénalités de demande manquée (3 000 DT/t).
- **Contraintes clés** : Bilan matière par produit/semaine, capacité des lignes réglées, atteinte des objectifs de formats (160 t/sem. BT, 25 t/sem. BD), unicité du réglage par ligne/semaine et mise en vrac obligatoire de la VC.
- **Résultats** : Coût total de **1 852 902 DT** (720 t en bouteilles, 150 t en bidons, ≈ 2 183 t en vrac). Met en évidence un **goulot d'étranglement sur l'embouteillage** (`LC1` limitée à 120 t/sem. face à 160 t demandées, générant 240 t de manque sur 6 semaines).

### M7 – Allocation aux marchés (`PL`)
- **Objectif** : Allouer chaque semaine les volumes conditionnés par M6 aux 6 marchés (**TN, IT, ES, FR, US, CN**) en maximisant la marge nette (prix de vente diminué du transport et du coût de stockage de 10 DT/t/sem.) tout en pénalisant fortement tout manque sur contrat (20 000 DT/t).
- **Contraintes clés** : Bilan de stock et ventes hebdomadaires, demande maximale par marché, respect des contrats minimum hebdomadaires et compatibilité produit/format par marché.
- **Résultats** : Vend **2 763 t** sur les 6 semaines pour une recette de **36,37 M DT** et un objectif de **35 995 931 DT** (IT 1 080 t, ES 813 t, US 360 t, FR 210 t, TN 150 t, CN 150 t). Les **24 contrats minimum** sont intégralement honorés (0 t de manque, boucle 1 non déclenchée).

### M8 – Ports et chemins d'export (`PLNE`)
- **Objectif** : Choisir pour chaque marché d'export (IT, ES, FR, US, CN) et chaque semaine un port d'expédition (**Sfax, Sousse ou Radès**) et l'itinéraire routier optimal sur le graphe tunisien (15 nœuds, 40 arcs orientés) depuis l'usine de Sousse, en minimisant la somme du transport routier, des frais portuaires et du fret maritime.
- **Contraintes clés** : Unicité du port par marché/semaine, conservation du flux routier entre Sousse et le port choisi, et capacité hebdomadaire des ports (Radès 400 t, Sfax 300 t, Sousse 120 t).
- **Résultats** : Coût total d'export de **393 580 DT** pour **2 612,5 t** exportées (150,65 DT/t en moyenne, distance routière moyenne de 140,8 km). Mobilise principalement **Radès** (chargé jusqu'à 95 %) et **Sousse**, Sfax jouant le rôle de capacité de secours.

### M9 – Tournées de livraison (`PLNE`)
- **Objectif** : Planifier chaque semaine les tournées de livraison (VRPTW) des **12 clients tunisiens** (25 t/sem. décidées par M7) depuis l'usine de Sousse (S04) avec une flotte de 3 camions de 10 t, en minimisant la distance totale parcourue (1,2 DT/km).
- **Contraintes clés** : Visite unique par client, conservation des flux et retour au dépôt, capacité maximale des camions (10 t), respect des fenêtres horaires clients (`[e_c, l_c]`), temps de service (30 min) et durée maximale de journée (12 h, de 6 h à 18 h), élimination des sous-tours par contraintes temporelles (Big-M).
- **Résultats** : Les 3 camions desservent les 12 clients par zones géographiques (Grand Tunis, Cap Bon/Sousse, Sahel/Sud) pour **936 km** et **1 123 DT/semaine**, soit **5 616 km** et **6 739 DT** sur les 6 semaines.

---

## Analyse de scénarios (S0 à S8)

Le moteur de scénarios (`orchestrator/scenario_engine.py` et `orchestrator/scenarios.json`) permet d'évaluer la robustesse de la chaîne face à 8 perturbations métier par rapport au scénario de référence (**S0**) :

| ID | Scénario | Modification appliquée | Modules impactés |
| :-: | --- | --- | --- |
| **S0** | Référence | Aucune perturbation | Tous (`M1` → `M9`) |
| **S1** | Sécheresse | Récolte et apports d'olives × 0,7 | `M1` → `M9`, Boucle 1 |
| **S2** | Récolte record | Récolte × 1,4 et budget d'ouverture porté à 1 100 000 DT | `M1`, `M2`, `M3` |
| **S3** | Panne à Sfax | Huilerie S01 (Sfax) interdite (`y_S01 = 0`) | `M1`, `M2`, `M3` |
| **S4** | Carburant +20 % | Coûts de transport olives, huile et camions × 1,2 | `M1`, `M2`, `M5`, `M8`, `M9` |
| **S5** | Boom de l'export | Demande export (IT, ES, FR, US, CN) × 1,25 | `M6`, `M7`, `M8` |
| **S6** | Manque de main-d'œuvre | `pool_saisonniers` 30 → 5 et `interim_max` 6 → 3 | `M4`, `M3`, Boucle 2 |
| **S7** | Norme plus stricte | Acidité maximale Extra Vierge 0,8 % → 0,6 % | `M5`, `M6`, `M7` |
| **S8** | 2e ligne d'embouteillage | Capacité de la ligne `LC1` 120 → 200 t/semaine | `M6`, `M7` |

---

## Structure du dépôt

```
zitflow/
├── app/                # Application Streamlit (accueil, pages M1–M9, Import, Carte, Scénarios, Tableau de bord)
├── common/             # Contrat de données (contract.py) et utilitaires I/O (io.py)
├── data/               # Script de génération (make_data.py), parametres.json, CSV de référence et SQLite
├── docs/               # Rapport d'optimisation (ZitFlow_Rapport_groupe 4.pdf) et compte rendu (ZitFlow_Compte_renduuu_groupe4.pdf)
├── mocks/              # Jeux de sorties fictives de secours par module
├── modules/            # Modules d'optimisation m1_localisation ... m9_tournees (optimizer.py, tests/)
├── orchestrator/       # Chaîne complète + boucles (run_all.py), définition et moteur de scénarios
├── outputs/            # Résultats générés par scénario (CSV + metrics.json)
├── report/             # Dossier réservé aux artefacts/captures de rapport
├── tests/              # Tests communs (données, contrat, orchestrateur, application)
└── tools/              # Validateur de contrat et cohérence (validate_contract.py, coherence.py)
```

---

## Équipe

| Membre | Nom | Pseudo GitHub | Module | Type | Tâche commune |
| :----: | --- | ------------- | ------ | :--: | ------------- |
| 1 | Malek Gdara | [malek-gdara](https://github.com/malek-gdara) | <img src="https://api.iconify.design/lucide/map-pin.svg?color=%231565c0&width=16&height=16" width="16" height="16" align="top"/> M1 Localisation | <img src="https://img.shields.io/badge/PLNE-1565c0?style=flat-square" align="top"/> | <img src="https://api.iconify.design/lucide/monitor.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> Structure Streamlit + Import |
| 2 | Malek Jlassi | [malak458](https://github.com/malak458) | <img src="https://api.iconify.design/lucide/shopping-basket.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> M2 Collecte | <img src="https://img.shields.io/badge/PL-2e7d32?style=flat-square" align="top"/> | <img src="https://api.iconify.design/lucide/folder-open.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> Données + tableau des sources |
| 3 | Yassine Lajmi | [Yassine-Lajmi](https://github.com/Yassine-Lajmi) | <img src="https://api.iconify.design/lucide/factory.svg?color=%23ef6c00&width=16&height=16" width="16" height="16" align="top"/> M3 Production | <img src="https://img.shields.io/badge/PLM-ef6c00?style=flat-square" align="top"/> | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> Validateur + tests |
| 4 | Eya Ammari | [Ammarieyaaa](https://github.com/Ammarieyaaa) | <img src="https://api.iconify.design/lucide/hard-hat.svg?color=%231565c0&width=16&height=16" width="16" height="16" align="top"/> M4 Personnel | <img src="https://img.shields.io/badge/PLNE-1565c0?style=flat-square" align="top"/> | <img src="https://api.iconify.design/lucide/chart-column.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> Tableau de bord + export Excel |
| 5 | May Nefzi | [nefzimay](https://github.com/nefzimay) | <img src="https://api.iconify.design/lucide/flask-conical.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> M5 Mélange | <img src="https://img.shields.io/badge/PL-2e7d32?style=flat-square" align="top"/> | <img src="https://api.iconify.design/lucide/sliders-horizontal.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> Moteur de scénarios |
| 6 | Maram Saidani | [maram-saidani](https://github.com/maram-saidani) | <img src="https://api.iconify.design/lucide/package.svg?color=%23ef6c00&width=16&height=16" width="16" height="16" align="top"/> M6 Conditionnement | <img src="https://img.shields.io/badge/PLM-ef6c00?style=flat-square" align="top"/> | <img src="https://api.iconify.design/lucide/file-text.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> Rapport + compte rendu |
| 7 | Mohamed Ali Frifita | [MohamedAliFrifita](https://github.com/MohamedAliFrifita) | <img src="https://api.iconify.design/lucide/globe.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> M7 Marchés | <img src="https://img.shields.io/badge/PL-2e7d32?style=flat-square" align="top"/> | <img src="https://api.iconify.design/lucide/repeat.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> Orchestrateur + boucles |
| 8 | Mayssa Souihi | [mayssa-05](https://github.com/mayssa-05) | <img src="https://api.iconify.design/lucide/anchor.svg?color=%231565c0&width=16&height=16" width="16" height="16" align="top"/> M8 Ports | <img src="https://img.shields.io/badge/PLNE-1565c0?style=flat-square" align="top"/> | <img src="https://api.iconify.design/lucide/map.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> Carte Folium |
| 9 | Raed Jani | [Raed-Jani](https://github.com/Raed-Jani) | <img src="https://api.iconify.design/lucide/truck.svg?color=%231565c0&width=16&height=16" width="16" height="16" align="top"/> M9 Tournées | <img src="https://img.shields.io/badge/PLNE-1565c0?style=flat-square" align="top"/> | <img src="https://api.iconify.design/lucide/git-branch.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> README, aide aux conflits de fusion, graphiques Plotly |

---

## c) Tableau d'avancement

| Membre | <img src="https://api.iconify.design/lucide/book-open.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> Lecture + install | <img src="https://api.iconify.design/lucide/flask-conical.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> Test à la main | <img src="https://api.iconify.design/lucide/file-text.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> Rapport + CR | Livrable 1 | Livrable 2 | Livrable 3 |
| :----: | :-: | :-: | :-: | ---------- | ---------- | ---------- |
| 1 | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> Structure Streamlit | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> Module M1 | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> Page Import |
| 2 | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> Données et mocks vérifiés | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> Module M2 | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> Sources et hypothèses |
| 3 | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> Module M3 | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> Validateur + 9 tests | |
| 4 | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> Module M4 | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> Tableau de bord + Excel | |
| 5 | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> Module M5 | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> Moteur de scénarios | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> 8 scénarios lancés |
| 6 | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> Gabarit rapport + schéma | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> Module M6 | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> Rapport + CR assemblés |
| 7 | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> Module M7 | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> Orchestrateur v1 | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> Boucles 1 et 2 |
| 8 | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> Carte Folium | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> Module M8 | |
| 9 | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> Aide aux conflits de fusion (en continu) | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> Module M9 | <img src="https://api.iconify.design/lucide/circle-check.svg?color=%232e7d32&width=16&height=16" width="16" height="16" align="top"/> README final + graphiques |

---

<div align="center">

<img src="https://api.iconify.design/game-icons/olive.svg?color=%236b8e23&width=16&height=16" width="16" height="16" align="top"/> **ZitFlow** · Projet de Recherche Opérationnelle · GL3 · INSAT · 2026

</div>
