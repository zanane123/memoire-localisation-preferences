# =====================================================================
#  Carte d'une instance (grille 100 x 100)
#
#  Lit les tables CSV nommées d'une instance (dossier "instances_tables")
#  et dessine les localisations candidates, les clients et les compétiteurs.
#    - Si SITES_OUVERTS est vide : chaque client est relié à son 1er choix.
#    - Si SITES_OUVERTS contient des sites (par ex. la solution de Gurobi) :
#      chaque client est relié au site ouvert qu'il préfère, sinon au
#      compétiteur le plus proche.
#
#  Lancer :  python carte_instance.py
#  Résultat : une image PNG dans le dossier "cartes"
#  À faire avant : lancer generateur_instances.py (crée les tables)
# =====================================================================
import math
import os
import pandas as pd
import matplotlib.pyplot as plt

# ---------------------------------------------------------------------
# Paramètres
# ---------------------------------------------------------------------
INSTANCE = "inst_25_50_5_01"          # nom du dossier de l'instance
DOSSIER_TABLES = "instances_tables"
SITES_OUVERTS = []                    # ex. [6, 13, 18, 21, 23] après la résolution
DOSSIER_CARTES = "cartes"


def lire_tables(dossier):
    """Lit les 4 tables de l'instance."""
    loc = pd.read_csv(os.path.join(dossier, "localisations.csv"))
    cli = pd.read_csv(os.path.join(dossier, "clients.csv"))
    comp = pd.read_csv(os.path.join(dossier, "competiteurs.csv"))
    pref = pd.read_csv(os.path.join(dossier, "preferences.csv"))
    return loc, cli, comp, pref


def choix_du_client(liste, ouverts):
    """Site où va le client : le 1er site ouvert de sa liste, sinon 0 (compétiteur).
    Si aucun site n'est donné comme ouvert, on prend simplement son 1er choix."""
    if not ouverts:
        return liste[0]
    for i in liste:
        if i == 0 or i in ouverts:
            return i
    return 0


def dessiner_carte(instance, ouverts):
    loc, cli, comp, pref = lire_tables(os.path.join(DOSSIER_TABLES, instance))
    pos_loc = {r.id: (r.x, r.y) for r in loc.itertuples()}
    pos_comp = [(r.x, r.y) for r in comp.itertuples()]
    # liste de préférences de chaque client (liste 1), triée par rang
    listes = (pref[pref.liste == 1].sort_values(["client", "rang"])
              .groupby("client")["localisation"].apply(list).to_dict())

    fig, ax = plt.subplots(figsize=(8, 8))
    nb_captes = 0
    for r in cli.itertuples():
        i = choix_du_client(listes[r.id], ouverts)
        if i == 0:   # va au compétiteur le plus proche
            cible = min(pos_comp, key=lambda c: math.dist((r.x, r.y), c))
            couleur = "#c62828"
        else:
            cible = pos_loc[i]
            couleur = "#2e7d32"
            nb_captes += 1
        ax.plot([r.x, cible[0]], [r.y, cible[1]], color=couleur, lw=0.7, alpha=0.5, zorder=1)

    ax.scatter(cli.x, cli.y, s=22, c="#1565c0", label=f"Client ({len(cli)})", zorder=3)
    couleurs_loc = ["#2e7d32" if i in ouverts else "#f9a825" for i in loc.id]
    ax.scatter(loc.x, loc.y, s=110, marker="^", c=couleurs_loc, edgecolors="black", zorder=4)
    # entrée de légende séparée, toujours orange (sinon elle prend la couleur du 1er site)
    ax.scatter([], [], s=110, marker="^", c="#f9a825", edgecolors="black",
               label=f"Localisation candidate ({len(loc)})")
    for r in loc.itertuples():
        ax.annotate(str(r.id), (r.x, r.y), xytext=(4, 4), textcoords="offset points", fontsize=8)
    ax.scatter(comp.x, comp.y, s=120, marker="s", c="#c62828", edgecolors="black", zorder=4,
               label=f"Compétiteur ({len(comp)})")
    if ouverts:
        ax.scatter([], [], s=110, marker="^", c="#2e7d32", edgecolors="black", label="Installation ouverte")
    ax.plot([], [], color="#2e7d32", label="Va chez nous" if ouverts else "Vers son 1er choix")
    ax.plot([], [], color="#c62828", label="Va chez le compétiteur")

    titre = f"Instance {instance}"
    if ouverts:
        titre += f" — {len(ouverts)} ouvertes, {nb_captes} clients captés sur {len(cli)}"
    ax.set_title(titre, fontweight="bold")
    ax.set_xlim(-3, 103); ax.set_ylim(-3, 103); ax.set_aspect("equal"); ax.grid(alpha=0.3)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.06), ncol=2, fontsize=8.5, frameon=False)
    plt.tight_layout()

    os.makedirs(DOSSIER_CARTES, exist_ok=True)
    nom = os.path.join(DOSSIER_CARTES, f"{instance}{'_solution' if ouverts else ''}.png")
    plt.savefig(nom, dpi=170)
    print("Carte enregistrée :", nom)
    plt.show()


if __name__ == "__main__":
    dessiner_carte(INSTANCE, SITES_OUVERTS)
