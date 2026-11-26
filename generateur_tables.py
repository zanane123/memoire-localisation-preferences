# =====================================================================
#  Générateur d'instances — version TABLES NOMMÉES seulement
#
#  Sur une grille 100 x 100, on tire au hasard les coordonnées :
#    - des localisations candidates (où l'on pourrait ouvrir une installation),
#    - des clients,
#    - des compétiteurs.
#  La liste de préférences de chaque client est basée sur la DISTANCE
#  (euclidienne) : les installations les plus proches sont préférées.
#  La liste s'arrête au compétiteur le plus proche, représenté par 0.
#
#  Lancer :  python generateur_instances.py
#  Résultat : 10 dossiers dans "instances_tables", 4 tables CSV chacun
#  (localisations, clients, competiteurs, preferences)
# =====================================================================
import math
import os
import random

# ---------------------------------------------------------------------
# Paramètres (à modifier au besoin)
# ---------------------------------------------------------------------
NB_INSTANCES = 10
NB_LOCALISATIONS = 25      # localisations candidates
NB_CLIENTS = 50
NB_COMPETITEURS = 5
NB_LISTES = 1              # listes de préférences par client (1 pour l'instant)
COUT_CONSTRUCTION = 100    # le même pour toutes les localisations
REVENU = 50                # le même pour tous les clients
TAILLE_GRILLE = 100        # coordonnées entières entre 0 et 100
GRAINE = 1                 # même graine = mêmes 10 instances
DOSSIER_TABLES = "instances_tables"


def distance(a, b):
    """Distance euclidienne entre deux points (x, y)."""
    return math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2)


def point_aleatoire(rng):
    """Un point (x, y) au hasard sur la grille."""
    return (rng.randint(0, TAILLE_GRILLE), rng.randint(0, TAILLE_GRILLE))


def liste_preferences(client, localisations, competiteurs):
    """Liste de préférences d'un client, basée sur la distance.

    On classe les localisations candidates de la plus proche à la plus
    éloignée, et on garde seulement celles qui sont PLUS PROCHES que le
    compétiteur le plus proche. On termine par 0 (le compétiteur).
    Les localisations sont numérotées à partir de 1.
    """
    d_comp = min(distance(client, c) for c in competiteurs)
    candidates = [(distance(client, loc), numero)
                  for numero, loc in enumerate(localisations, start=1)
                  if distance(client, loc) < d_comp]
    candidates.sort()                       # de la plus proche à la plus loin
    return [numero for _, numero in candidates] + [0]


def generer_instance(rng):
    """Crée une instance : localisations, clients, compétiteurs, listes."""
    localisations = [point_aleatoire(rng) for _ in range(NB_LOCALISATIONS)]
    clients = [point_aleatoire(rng) for _ in range(NB_CLIENTS)]
    competiteurs = [point_aleatoire(rng) for _ in range(NB_COMPETITEURS)]
    listes = [[liste_preferences(c, localisations, competiteurs)
               for _ in range(NB_LISTES)] for c in clients]
    return localisations, clients, competiteurs, listes


def ecrire_tables(dossier, localisations, clients, competiteurs, listes):
    """Écrit la même instance en 4 tables CSV avec des colonnes nommées.

    localisations.csv : id, cout_construction, x, y
    clients.csv       : id, revenu, x, y
    competiteurs.csv  : id, x, y
    preferences.csv   : client, liste, rang, localisation   (une ligne par choix ; 0 = compétiteur)
    Ces tables se lisent dans Excel ou avec pandas.
    """
    os.makedirs(dossier, exist_ok=True)
    with open(os.path.join(dossier, "localisations.csv"), "w") as f:
        f.write("id,cout_construction,x,y\n")
        for i, (x, y) in enumerate(localisations, start=1):
            f.write(f"{i},{COUT_CONSTRUCTION},{x},{y}\n")
    with open(os.path.join(dossier, "clients.csv"), "w") as f:
        f.write("id,revenu,x,y\n")
        for j, (x, y) in enumerate(clients, start=1):
            f.write(f"{j},{REVENU},{x},{y}\n")
    with open(os.path.join(dossier, "competiteurs.csv"), "w") as f:
        f.write("id,x,y\n")
        for k, (x, y) in enumerate(competiteurs, start=1):
            f.write(f"{k},{x},{y}\n")
    with open(os.path.join(dossier, "preferences.csv"), "w") as f:
        f.write("client,liste,rang,localisation\n")
        for j, listes_client in enumerate(listes, start=1):
            for q, liste in enumerate(listes_client, start=1):
                for rang, i in enumerate(liste, start=1):
                    f.write(f"{j},{q},{rang},{i}\n")



if __name__ == "__main__":
    rng = random.Random(GRAINE)
    for k in range(1, NB_INSTANCES + 1):
        loc, cli, comp, listes = generer_instance(rng)
        nom = os.path.join(DOSSIER_TABLES, f"inst_{NB_LOCALISATIONS}_{NB_CLIENTS}_{NB_COMPETITEURS}_{k:02d}")
        ecrire_tables(nom, loc, cli, comp, listes)
        longueurs = [len(l[0]) - 1 for l in listes]
        print(f"{nom} : longueur moyenne des listes = {sum(longueurs) / len(longueurs):.2f}, "
              f"clients sans aucun choix = {longueurs.count(0)}")
