"""Régénère les faux fichiers de sortie (mocks/) de chaque module.

Usage : python tools/make_mocks.py      (après python data/make_data.py)

Les mocks respectent le contrat (partie D) et sont cohérents avec les « résultats de
référence » de la partie E : huileries ouvertes Sfax, Sidi Bouzid, Kairouan, Nabeul ;
~ 3 050 t d'huile ; ~ 83 % d'extra vierge ; 120 t de bouteilles par semaine ; ventes
TN 25 t, IT 180 t, FR 35 t, US 60 t, CN 25 t par semaine ; export par Radès sauf ES par Sousse.

Ce ne sont PAS des solutions optimales : ce sont des valeurs plausibles, calculées par des
règles simples, pour que chaque membre puisse coder sans attendre les autres.
Fichiers qui alimentent un autre module : complets sur 6 semaines. Les autres : 5 à 15 lignes.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import pandas as pd

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from common.contract import CONTRACT, MODULES, PRODUCER  # noqa: E402
from common.io import distance_km, load_params, prix_vente, read_data  # noqa: E402

MOCKS = RACINE / "mocks"
P = load_params()
SEMAINES = list(range(1, len(P["profil_recolte"]) + 1))
HYPOTHESE_MOCK = "fichier factice généré par tools/make_mocks.py (pas une solution optimale)"

# Rattachement plausible des zones (respecte H × capacité et la distance max).
OUVERTES = ["S01", "S02", "S03", "S07"]
AFFECTATION = {"Z01": "S02", "Z05": "S02",
               "Z02": "S01", "Z04": "S01", "Z11": "S01", "Z12": "S01",
               "Z03": "S03", "Z06": "S03", "Z10": "S03",
               "Z07": "S07", "Z08": "S07", "Z09": "S07"}
# Tailles des modèles de référence (partie E) : (nb_variables, nb_contraintes).
TAILLES = {"M1": (104, 142), "M2": (360, 156), "M3": (96, 76), "M4": (72, 72), "M5": (216, 90),
           "M6": (108, 78), "M7": (414, 372), "M8": (1290, 498), "M9": (543, 636)}


def r3(x: float) -> float:
    return round(float(x), 3)


def ecrire(fichier: str, lignes: list) -> pd.DataFrame:
    df = pd.DataFrame(lignes, columns=CONTRACT[fichier])
    dossier = MOCKS / MODULES[PRODUCER[fichier]]
    dossier.mkdir(parents=True, exist_ok=True)
    df.to_csv(dossier / fichier, index=False, encoding="utf-8", lineterminator="\n")
    return df


def metrics(module: str, objectif: float, indicateurs: dict) -> None:
    nv, nc = TAILLES[module]
    m = {"module": module, "statut": "mock", "objectif": round(float(objectif), 2),
         "temps_resolution_s": 0.0, "nb_variables": nv, "nb_contraintes": nc,
         "indicateurs": indicateurs, "hypotheses": [HYPOTHESE_MOCK]}
    with open(MOCKS / MODULES[module] / "metrics.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(m, f, ensure_ascii=False, indent=2)


def main() -> None:
    zones = read_data("zones.csv").set_index("id_zone")
    sites = read_data("sites_candidats.csv").set_index("id_site")
    recolte = read_data("recolte.csv")
    qual = read_data("qualites.csv").set_index("id_qualite")
    marches = read_data("marches.csv").set_index("id_marche")
    formats = read_data("formats.csv").set_index("id_format")
    clients = read_data("clients.csv").set_index("id_client")
    noeuds = read_data("noeuds.csv").set_index("id_noeud")
    ports = read_data("ports.csv").set_index("id_port")
    fret = read_data("fret.csv").set_index(["id_port", "id_marche"])["fret_dt_t"]
    j7 = P["jours_semaine"]

    # ---------------- M1 ----------------
    ouv = sites.loc[OUVERTES].reset_index()
    ecrire("huileries_ouvertes.csv", ouv[CONTRACT["huileries_ouvertes.csv"]].values.tolist())
    dist = {z: distance_km(zones.at[z, "lat"], zones.at[z, "lon"], sites.at[s, "lat"], sites.at[s, "lon"])
            for z, s in AFFECTATION.items()}
    ecrire("affectation_zones.csv", [(z, AFFECTATION[z], r3(dist[z])) for z in sorted(AFFECTATION)])
    fixe = float(sites.loc[OUVERTES, "cout_fixe_dt"].sum())
    transport = sum(P["cout_tkm_olives"] * zones.at[z, "apport_t"] * dist[z] for z in AFFECTATION)
    metrics("M1", fixe + transport, {"nb_huileries_ouvertes": len(OUVERTES), "cout_fixe_dt": fixe,
                                     "cout_transport_dt": round(transport, 2)})

    # ---------------- M2 : capacité hebdomadaire = 7 × cap/jour ; l'excédent est perdu ----------------
    collecte, perdues = [], []
    recu = {}  # (site, semaine) -> t reçues
    for s_ in OUVERTES:
        cap_sem = j7 * sites.at[s_, "capacite_t_jour"]
        zs = [z for z, s in AFFECTATION.items() if s == s_]
        for t in SEMAINES:
            offre = {z: float(recolte.query("id_zone == @z and semaine == @t")["olives_t"].iloc[0]) for z in zs}
            exces = max(0.0, sum(offre.values()) - cap_sem)
            z_max = max(offre, key=offre.get)  # la perte est imputée à la plus grosse zone
            for z in zs:
                envoye = offre[z] - (exces if z == z_max else 0.0)
                collecte.append((z, s_, t, r3(envoye)))
            if exces > 0:
                perdues.append((z_max, t, r3(exces)))
            recu[(s_, t)] = sum(offre.values()) - exces
    collecte.sort(key=lambda r: (r[2], r[0]))
    ecrire("collecte.csv", collecte)
    perdues.sort(key=lambda r: (r[1], r[0]))
    ecrire("olives_perdues.csv", perdues[:15])
    tot_perdu = sum(p[2] for p in perdues)
    cout_m2 = sum(P["cout_tkm_olives"] * dist[z] * v for z, _, _, v in collecte) + \
        P["penalite_olive_perdue_dt_t"] * tot_perdu
    metrics("M2", cout_m2, {"olives_perdues_t": round(tot_perdu, 1),
                            "part_perdue_pct": round(100 * tot_perdu / recolte["olives_t"].sum(), 2)})

    # ---------------- M3 : tout est trituré frais (aucun stock dans le cas de référence) ----------------
    # olives_stockees_t = olives MISES EN STOCK la semaine t (convention du groupe) : 0 ici.
    production, huile = [], {}
    rho = P["rendement"]
    for s_ in OUVERTES:
        cap_ligne = sites.at[s_, "capacite_t_jour"] / sites.at[s_, "nb_lignes"] * j7
        for t in SEMAINES:
            r = recu[(s_, t)]
            w = min(int(sites.at[s_, "nb_lignes"]), math.ceil(r / cap_ligne - 1e-9))
            h = {q: rho * qual.at[q, "part_fraiches"] * r for q in qual.index}
            huile[(s_, t)] = h
            production.append((s_, t, r3(r), 0.0, w, r3(h["Q1"]), r3(h["Q2"]), r3(h["Q3"])))
    df_prod = ecrire("production.csv", production)
    tot_huile = df_prod[["huile_Q1_t", "huile_Q2_t", "huile_Q3_t"]].sum().sum()
    metrics("M3", P["cout_lancement_ligne_dt"] * df_prod["lignes_lancees"].sum()
            + P["cout_trituration_dt_t"] * df_prod["olives_fraiches_t"].sum(),
            {"huile_totale_t": round(tot_huile, 1), "olives_stockees_t": 0.0})

    # ---------------- M4 : permanents, puis saisonniers, puis intérimaires ----------------
    personnel, cout_m4 = [], 0.0
    for s_, t, _fraiches, _stockees, w, *_huile in production:
        req = P["postes_par_ligne_jour"] * w
        h_ = min(P["pool_saisonniers"], max(0, req - P["permanents"]))
        i_ = min(P["interim_max"], max(0, req - P["permanents"] - h_))
        e_ = max(0, req - P["permanents"] - h_ - i_)
        # Convention du groupe (common/contract.py, CONVENTIONS) :
        lignes_max = (int(sites.at[s_, "nb_lignes"]) if e_ == 0
                      else (P["permanents"] + h_ + i_) // P["postes_par_ligne_jour"])
        personnel.append((s_, t, req, P["permanents"], h_, i_, e_, lignes_max))
        cout_m4 += j7 * (P["smag_dt_jour"] * h_ + P["interim_dt_jour"] * i_)
    ecrire("personnel.csv", personnel)
    metrics("M4", cout_m4, {"cout_salarial_dt": round(cout_m4, 2), "postes_non_couverts": 0})

    # ---------------- M5 : Q1 en EV ; Q2 et Q3 partagés pour saturer l'acidité de l'EV et de la V -----
    # Avec 55/30/15 % : EV reçoit Q1 + 13/18 de Q2 + 4/9 de Q3 (acidité 0,8 %), V le reste (2,0 %).
    part_ev = {"Q1": 1.0, "Q2": 13 / 18, "Q3": 4 / 9}
    melange, finis = [], []
    for t in SEMAINES:
        vol = {"EV": 0.0, "V": 0.0}
        acid = {"EV": 0.0, "V": 0.0}
        for s_ in OUVERTES:
            for q in ["Q1", "Q2", "Q3"]:
                for p_, part in (("EV", part_ev[q]), ("V", 1 - part_ev[q])):
                    x = huile[(s_, t)][q] * part
                    if x > 1e-9:
                        melange.append((s_, q, p_, t, r3(x)))
                        vol[p_] += x
                        acid[p_] += x * qual.at[q, "acidite_pct"]
        for p_ in ("EV", "V"):
            finis.append((p_, t, r3(vol[p_]), round(acid[p_] / vol[p_], 3)))
    ecrire("melange.csv", melange)
    df_finis = ecrire("produits_finis.csv", finis)
    vol_ev = df_finis.query("id_produit == 'EV'")["volume_t"].sum()
    metrics("M5", sum(prix_vente(p_, "VR", "IT") * v for p_, _, v, _ in finis),
            {"volume_EV_t": round(vol_ev, 1),
             "volume_V_t": round(df_finis.query("id_produit == 'V'")["volume_t"].sum(), 1),
             "volume_VC_t": 0.0, "part_EV_pct": round(100 * vol_ev / df_finis["volume_t"].sum(), 1)})

    # ---------------- M6 : LC1 sur BT (120 t), LC2 sur BD (objectif 25 t), le reste en vrac --------
    cap_lc1 = 120.0
    obj_bt = float(marches.loc[marches["formats"].str.contains("BT"), "demande_t_sem"].sum())  # 160
    obj_bd = float(marches.loc[marches["formats"].str.contains("BD"), "demande_t_sem"].sum())  # 25
    cond, lignes_f, cout_m6 = [], [], 0.0
    for t in SEMAINES:
        ev = df_finis.query("id_produit == 'EV' and semaine == @t")["volume_t"].iloc[0]
        v = df_finis.query("id_produit == 'V' and semaine == @t")["volume_t"].iloc[0]
        bt, bd = min(cap_lc1, ev), min(obj_bd, ev - min(cap_lc1, ev))
        vr = ev - bt - bd
        cond += [("EV", "BT", t, r3(bt)), ("EV", "BD", t, r3(bd)), ("EV", "VR", t, r3(vr)), ("V", "VR", t, r3(v))]
        lignes_f += [("LC1", t, "BT"), ("LC2", t, "BD")]
        cout_m6 += sum(formats.at[f, "cout_emballage_dt_t"] * x for f, x in (("BT", bt), ("BD", bd), ("VR", vr + v)))
        cout_m6 += 2 * P["cout_changement_format_dt"] + P["penalite_format_manque_dt_t"] * max(0, obj_bt - bt)
    df_cond = ecrire("conditionnement.csv", cond)
    ecrire("lignes_format.csv", lignes_f)
    metrics("M6", cout_m6, {"bouteilles_manquantes_t": round(len(SEMAINES) * max(0, obj_bt - cap_lc1), 1)})

    # ---------------- M7 : bouteilles US > CN > FR ; bidons TN ; vrac IT puis ES (EV avant V) --------
    ventes, manques, stock = [], [], {}
    for t in SEMAINES:
        dispo = {(r.id_produit, r.id_format): r.volume_t + stock.get((r.id_produit, r.id_format), 0.0)
                 for r in df_cond.query("semaine == @t").itertuples()}
        vendu = {m: 0.0 for m in marches.index}
        ordre = [("EV", "BT", "US"), ("EV", "BT", "CN"), ("EV", "BT", "FR"), ("EV", "BD", "TN"),
                 ("EV", "VR", "IT"), ("V", "VR", "IT"), ("EV", "VR", "ES"), ("V", "VR", "ES")]
        for p_, f, m in ordre:
            x = min(dispo.get((p_, f), 0.0), marches.at[m, "demande_t_sem"] - vendu[m])
            if x > 1e-9:
                dispo[(p_, f)] -= x
                vendu[m] += x
                ventes.append((p_, f, m, t, r3(x), round(x * prix_vente(p_, f, m), 2)))
        stock = dispo
        for m in ["TN", "IT", "ES", "US"]:  # marchés avec un contrat minimum
            if t <= 3:
                manques.append((m, t, r3(max(0.0, marches.at[m, "contrat_min_t_sem"] - vendu[m]))))
    df_ventes = ecrire("ventes.csv", ventes)
    ecrire("manques.csv", manques)
    marge = sum(v - x * marches.at[m, "transport_dt_t"] for _, _, m, _, x, v in ventes)
    metrics("M7", marge, {"recette_dt": round(df_ventes["recette_dt"].sum(), 2), "marge_dt": round(marge, 2),
                          "ventes_t_par_marche": {m: round(df_ventes.query("id_marche == @m")["volume_t"].sum(), 1)
                                                  for m in marches.index}})

    # ---------------- M8 : référence = IT, FR, US, CN par Radès ; ES par Sousse (semaines 1 et 2) -----
    nom = noeuds["nom"].to_dict()
    chemins = {"P3": (["N01", "N07", "N08", "N12"], 53.7 + 47.1 + 66.4), "P2": (["N01"], 0.0)}
    routes, cout_m8 = [], 0.0
    for t in (1, 2):
        for m in ["IT", "ES", "FR", "US", "CN"]:
            port = "P2" if m == "ES" else "P3"
            vol = df_ventes.query("id_marche == @m and semaine == @t")["volume_t"].sum()
            noeuds_ch, km = chemins[port]
            cout = vol * (P["cout_tkm_huile"] * km + ports.at[port, "frais_dt_t"] + fret[(port, m)])
            cout_m8 += cout
            routes.append((m, t, port, ">".join(nom[n] for n in noeuds_ch), round(km, 1), round(cout, 2)))
    ecrire("routes_export.csv", routes)
    metrics("M8", cout_m8, {"ports_utilises": ["P2", "P3"]})

    # ---------------- M9 : semaine 1, 3 camions, 12 clients ----------------
    usine = P["usine"]
    pos = {usine: (sites.at[usine, "lat"], sites.at[usine, "lon"])}
    pos.update({c: (clients.at[c, "lat"], clients.at[c, "lon"]) for c in clients.index})
    tn_s1 = df_ventes.query("id_marche == 'TN' and semaine == 1")["volume_t"].sum()
    circuits = {1: ["C07", "C08", "C09", "C10", "C12"], 2: ["C11", "C03", "C04"], 3: ["C06", "C05", "C02", "C01"]}
    tournees, km_tot = [], 0.0
    for k, circuit in circuits.items():
        h, prec = 0.0, usine
        for o, c in enumerate(circuit + [usine], start=1):
            d = distance_km(*pos[prec], *pos[c])
            h += (P["service_min"] if prec != usine else 0) + d / P["vitesse_kmh"] * 60
            if c != usine:
                h = max(h, clients.at[c, "debut_min"])  # attente si le camion arrive en avance
            q = tn_s1 * clients.at[c, "part_demande"] if c != usine else 0.0
            tournees.append((1, k, o, prec, c, round(d, 1), round(h, 1), r3(q)))
            km_tot += d
            prec = c
    ecrire("tournees.csv", tournees)
    metrics("M9", P["cout_km_camion"] * km_tot, {"km": round(km_tot, 1), "nb_camions": len(circuits)})

    print("Mocks régénérés dans mocks/ :")
    for f in CONTRACT:
        n = len(pd.read_csv(MOCKS / MODULES[PRODUCER[f]] / f))
        print(f"  {MODULES[PRODUCER[f]]}/{f} : {n} lignes")


if __name__ == "__main__":
    main()
