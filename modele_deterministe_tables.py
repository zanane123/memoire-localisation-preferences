# =====================================================================
#  Modèle déterministe — lecture des TABLES NOMMÉES + Gurobi
#
#  L'instance est lue dans un dossier de instances_tables/ :
#     localisations.csv  : id, cout_construction, x, y
#     clients.csv        : id, revenu, x, y
#     preferences.csv    : client, liste, rang, localisation  (0 = compétiteur)
#     (competiteurs.csv sert seulement à la carte)
#
#  Lancer :  python modele_deterministe_tables.py instances_tables/inst_25_50_5_01
#            (sans paramètre : l'instance par défaut ci-dessous)
#
#  Modèle : objectif (1), liaison (2), satisfaction (3), barrière (4)
#  et nombre fixe d'installations (6) : écrits par Hamza.
#  Chaque exécution ajoute une ligne dans resultats.csv.
# =====================================================================
import csv
import os
import sys
from datetime import datetime
import pandas as pd
import gurobipy as gp
from gurobipy import GRB

DOSSIER_PAR_DEFAUT = "instances_tables/inst_25_50_5_01"
# Nombre d'installations à ouvrir :
#   P = 5     -> on ouvre exactement 5 sites (modèle demandé par le prof. Jena)
#   P = 3, 8… -> on ouvre exactement ce nombre de sites
#   P = None  -> pas de contrainte : le modèle choisit lui-même combien ouvrir
P = None
FICHIER_RESULTATS = "resultats.csv"    # tableau rempli automatiquement à chaque exécution


# ---------------------------------------------------------------------
# 1. Lecture de l'instance (tables nommées)
# ---------------------------------------------------------------------
def lire_tables(dossier):
    """Lit les 4 tables d'une instance et renvoie I, J, f, r, sigma
    (exactement les mêmes données que lire_instance du format de Jena)."""
    loc = pd.read_csv(os.path.join(dossier, "localisations.csv"))
    cli = pd.read_csv(os.path.join(dossier, "clients.csv"))
    pref = pd.read_csv(os.path.join(dossier, "preferences.csv"))

    # Les sites et leur coût : une ligne par site
    I = loc["id"].tolist()
    f = dict(zip(loc["id"], loc["cout_construction"]))

    # Les clients et leur revenu : une ligne par client
    J = cli["id"].tolist()
    revenu = dict(zip(cli["id"], cli["revenu"]))

    # Les listes : on garde la liste 1 (modèle déterministe), triée par rang,
    # puis on regroupe les sites de chaque client dans une liste Python
    liste1 = pref[pref["liste"] == 1].sort_values(["client", "rang"])
    sigma = liste1.groupby("client")["localisation"].apply(list).to_dict()

    # Revenu r_ij : le revenu du client j, quel que soit le site i
    r = {(i, j): revenu[j] for i in I for j in J}
    return I, J, f, r, sigma


# ---------------------------------------------------------------------
# 2. Préparation : rang de chaque site et paramètre a_ij
# ---------------------------------------------------------------------
def preparer(I, sigma):
    """rang[i, j] = position du site i dans la liste de j (0 = 1er choix) ;
    a[i, j] = 1 si i est classé avant le compétiteur (0) dans la liste de j."""
    rang = {(i, j): p for j, liste in sigma.items() for p, i in enumerate(liste)}
    a = {(i, j): int((i, j) in rang and rang[i, j] < rang[0, j])
         for i in I for j in sigma}
    return rang, a


# ---------------------------------------------------------------------
# 3. Le modèle
# ---------------------------------------------------------------------
def construire_modele(I, J, f, r, rang, a, p):
    m = gp.Model("deterministe")
    paires = [(i, j) for i in I for j in J if a[i, j] == 1]   # x seulement si a_ij = 1
    y = m.addVars(I, vtype=GRB.BINARY, name="y")
    x = m.addVars(paires, vtype=GRB.BINARY, name="x")

    # TODO 1 : objectif  max  somme r_ij x_ij - somme f_i y_i
    m.setObjective(
        gp.quicksum(r[i, j] * x[i, j] for (i, j) in paires)
        - gp.quicksum(f[i] * y[i] for i in I),
        GRB.MAXIMIZE
    )

    # TODO 2 : liaison  x_ij <= a_ij * y_i  pour chaque paire (i, j)
    m.addConstrs(
        (x[i, j] <= a[i, j] * y[i] for (i, j) in paires),
        name="liaison"
    )

    # TODO 3 : satisfaction  somme_l x_lj >= a_ij * y_i  pour chaque paire (i, j)
    m.addConstrs(
        (gp.quicksum(x[l, j2] for (l, j2) in paires if j2 == j) >= a[i, j] * y[i]
         for (i, j) in paires),
        name="satisfaction"
    )

    # TODO 4 : barrière  a_ij * y_i + somme_{ell moins bien classé que i} x_ell,j <= a_ij
    m.addConstrs(
        (a[i, j] * y[i]
         + gp.quicksum(x[ell, j2] for (ell, j2) in paires
                       if j2 == j and rang[i, j] < rang[ell, j])
         <= a[i, j]
         for (i, j) in paires),
        name="barriere"
    )

    # TODO 5 : ouvrir exactement p installations  somme_i y_i = p
    #          (seulement si p est donné ; avec P = None, le modèle choisit lui-même)
    if p is not None:
        m.addConstr(
            gp.quicksum(y[i] for i in I) == p,
            name="nombre_sites_ouverts"
        )

    return m, y, x, paires


# ---------------------------------------------------------------------
# 4. Affichage de la solution
# ---------------------------------------------------------------------
def afficher_solution(m, I, J, y, x, paires):
    ouverts = [i for i in I if y[i].X > 0.5]
    captes = [j for (i, j) in paires if x[i, j].X > 0.5]
    print()
    print("Statut :", m.Status, "| objectif :", round(m.ObjVal, 2),
          "| temps :", round(m.Runtime, 2), "s | gap :", f"{100 * m.MIPGap:.2f} %")
    print("Sites ouverts :", ouverts)
    print("Clients captés :", len(captes), "sur", len(J))
    for (i, j) in paires:
        if x[i, j].X > 0.5:
            print(f"  client {j} -> site {i}")


# ---------------------------------------------------------------------
# 5. Enregistrer le résultat dans le tableau (une ligne par exécution)
# ---------------------------------------------------------------------
def enregistrer_resultat(nom_fichier, m, I, J, y, x, paires, p):
    """Ajoute une ligne au fichier resultats.csv (créé s'il n'existe pas).
    Séparateur « ; » : le fichier s'ouvre directement dans Excel en français."""
    ouverts = [i for i in I if y[i].X > 0.5]
    captes = [j for (i, j) in paires if x[i, j].X > 0.5]
    ligne = {
        "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "instance": os.path.basename(nom_fichier),
        "p": p,
        "statut": m.Status,
        "objectif": round(m.ObjVal, 2),
        "borne": round(m.ObjBound, 2),
        "gap_%": round(100 * m.MIPGap, 4),
        "temps_s": round(m.Runtime, 3),
        "noeuds": int(m.NodeCount),
        "clients_captes": len(captes),
        "nb_clients": len(J),
        "sites_ouverts": " ".join(str(i) for i in ouverts),
    }
    nouveau = not os.path.exists(FICHIER_RESULTATS)
    with open(FICHIER_RESULTATS, "a", newline="", encoding="utf-8-sig") as f:
        ecrivain = csv.DictWriter(f, fieldnames=list(ligne), delimiter=";")
        if nouveau:
            ecrivain.writeheader()                     # titres des colonnes, la 1re fois seulement
        # virgule décimale (0,026 au lieu de 0.026) pour un Excel en français
        ecrivain.writerow({k: str(v).replace(".", ",") if isinstance(v, float) else v
                           for k, v in ligne.items()})
    print(f"Résultat ajouté dans {FICHIER_RESULTATS}")


if __name__ == "__main__":
    dossier = sys.argv[1] if len(sys.argv) > 1 else DOSSIER_PAR_DEFAUT
    I, J, f, r, sigma = lire_tables(dossier)
    print(f"Instance {dossier} : {len(I)} sites, {len(J)} clients, p = {P}")
    rang, a = preparer(I, sigma)
    m, y, x, paires = construire_modele(I, J, f, r, rang, a, P)
    m.optimize()
    m.write("modele.lp")          # ouvre ce fichier pour vérifier ce que tu as écrit
    afficher_solution(m, I, J, y, x, paires)
    enregistrer_resultat(dossier, m, I, J, y, x, paires, P)