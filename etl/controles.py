from sqlalchemy import text
from config import engine

TOLERANCE = 1          # en francs, pour absorber les arrondis
STATUT_CA = "VALIDEE"  # seules ces ventes comptent dans le chiffre d'affaires

# (nom du contrôle, requête staging, requête entrepôt)
CONTROLES = [
    ("Nombre de lignes de vente",
     "SELECT COUNT(*) FROM new_data.lignes_ventes",
     "SELECT COUNT(*) FROM sid_data.fait_ventes"),

    ("Nombre de relevés de stock",
     "SELECT COUNT(*) FROM new_data.stocks",
     "SELECT COUNT(*) FROM sid_data.fait_stocks"),

    ("Montant total, tous statuts",
     "SELECT COALESCE(SUM(montant_ligne), 0) FROM new_data.lignes_ventes",
     "SELECT COALESCE(SUM(montant_net), 0) FROM sid_data.fait_ventes"),

    # les jointures vérifient aussi qu'aucune vente ne perd sa dimension
    ("Chiffre d'affaires",
     """SELECT COALESCE(SUM(l.montant_ligne), 0)
        FROM new_data.lignes_ventes l
        JOIN new_data.ventes v ON v.numero_vente = l.numero_vente
        WHERE v.statut_vente = :statut""",
     """SELECT COALESCE(SUM(f.montant_net), 0)
        FROM sid_data.fait_ventes f
        JOIN sid_data.dim_date d ON d.id_date = f.id_date
        JOIN sid_data.dim_client c ON c.id_client = f.id_client
        JOIN sid_data.dim_magasin m ON m.id_magasin = f.id_magasin
        JOIN sid_data.dim_produit p ON p.id_produit = f.id_produit
        WHERE f.statut_vente = :statut"""),
]


def lire_valeur(con, requete):
    parametres = {"statut": STATUT_CA} if ":statut" in requete else {}
    return con.execute(text(requete), parametres).scalar()


def main():
    erreurs = []
    with engine.connect() as con:
        for nom, req_staging, req_entrepot in CONTROLES:
            staging = lire_valeur(con, req_staging)
            entrepot = lire_valeur(con, req_entrepot)
            ecart = abs(staging - entrepot)
            # un nombre de lignes doit être exact, un montant peut différer d'un arrondi
            limite = 0 if nom.startswith("Nombre") else TOLERANCE
            resultat = "OK" if ecart <= limite else "ERREUR"
            print(f"{resultat:6} {nom} : staging {staging}, entrepôt {entrepot}, écart {ecart}")
            if resultat == "ERREUR":
                erreurs.append(nom)

    if erreurs:
        raise ValueError("contrôles en échec : " + ", ".join(erreurs))


if __name__ == "__main__":
    main()