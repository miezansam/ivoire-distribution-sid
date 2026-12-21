from sqlalchemy import text
import pandas as pd
from config import engine

MOIS = ["Janvier", "Février", "Mars", "Avril", "Mai", "Juin", "Juillet",
        "Août", "Septembre", "Octobre", "Novembre", "Décembre"]
JOURS = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]


def lire(con, table, schema="new_data"):
    return pd.read_sql(text(f"SELECT * FROM {schema}.{table}"), con)


def charger(con, df, table):
    df.to_sql(table, con, schema="sid_data", if_exists="append", index=False)
    print(f"{table:12} {len(df):>5} lignes chargées")


def vers_id_date(colonne):
    return pd.to_datetime(colonne).dt.strftime("%Y%m%d").astype(int)


def construire_dim_date(ventes, stocks):
    dates = pd.to_datetime(pd.concat([ventes["date_vente"], stocks["date_inventaire"]]))
    # années complètes, pour ne pas avoir de trou dans le calendrier
    jours = pd.date_range(f"{dates.min().year}-01-01", f"{dates.max().year}-12-31")
    return pd.DataFrame({
        "id_date": jours.strftime("%Y%m%d").astype(int),
        "date_complete": jours.date,
        "date_fr": jours.strftime("%d/%m/%Y"),
        "jour": jours.day,
        "mois": jours.month,
        "nom_mois": [MOIS[m - 1] for m in jours.month],
        "trimestre": jours.quarter,
        "annee": jours.year,
        "jour_semaine": [JOURS[j] for j in jours.day_of_week],
        "est_weekend": jours.day_of_week >= 5,
    })


def charger_dim_client(con, clients, ventes):
    # membre -1 : accueille les ventes sans code client
    inconnu = pd.DataFrame([{"id_client": -1, "code_client": "INCONNU",
                             "nom": "Client inconnu", "est_reference": False}])
    charger(con, inconnu, "dim_client")

    charger(con, clients.drop(columns=["telephone", "email"]), "dim_client")

    # codes présents dans les ventes mais absents du fichier clients
    codes = sorted(set(ventes["code_client"].dropna()) - set(clients["code_client"]))
    non_ref = pd.DataFrame({"code_client": codes, "nom": "Client non référencé",
                            "est_reference": False})
    charger(con, non_ref, "dim_client")


def construire_dim_produit(produits, fournisseurs):
    noms = fournisseurs[["code_fournisseur", "raison_sociale"]]
    df = produits.merge(noms, on="code_fournisseur", how="left")
    df = df.rename(columns={"raison_sociale": "nom_fournisseur"})
    df = df.drop(columns=["date_creation"])
    # première version : date ancienne pour couvrir toutes les ventes passées
    df["date_debut"] = pd.Timestamp("1900-01-01").date()
    df["est_courant"] = True
    return df


def ajouter_id_produit(df, col_date, dim_produit):
    versions = dim_produit[["id_produit", "code_produit", "date_debut", "date_fin"]]
    df = df.merge(versions, on="code_produit")
    jour = pd.to_datetime(df[col_date])
    debut = pd.to_datetime(df["date_debut"])
    fin = pd.to_datetime(df["date_fin"])
    # on garde la version du produit valable le jour du fait
    return df[(jour >= debut) & (fin.isna() | (jour <= fin))]


def construire_fait_ventes(lignes, ventes, ids_clients, ids_magasins, dim_produit):
    df = lignes.merge(ventes, on="numero_vente")
    df = ajouter_id_produit(df, "date_vente", dim_produit)
    df["id_date"] = vers_id_date(df["date_vente"])
    df["id_client"] = df["code_client"].fillna("INCONNU").map(ids_clients)
    df["id_magasin"] = df["code_magasin"].map(ids_magasins)
    df["montant_brut"] = (df["quantite"] * df["prix_unitaire"]).round(2)
    df["montant_net"] = (df["montant_brut"] * (1 - df["remise"])).round(2)
    return df[["id_ligne", "numero_vente", "id_date", "id_client", "id_magasin",
               "id_produit", "mode_paiement", "statut_vente", "quantite",
               "prix_unitaire", "remise", "montant_brut", "montant_net"]]


def construire_fait_stocks(stocks, ids_magasins, dim_produit):
    df = ajouter_id_produit(stocks, "date_inventaire", dim_produit)
    df["id_date"] = vers_id_date(df["date_inventaire"])
    df["id_magasin"] = df["code_magasin"].map(ids_magasins)
    return df[["id_stock", "id_date", "id_magasin", "id_produit",
               "quantite_stock", "stock_minimum"]]


def verifier(nom, attendu, obtenu):
    if attendu != obtenu:
        raise ValueError(f"{nom} : {attendu} lignes attendues, {obtenu} obtenues")


def main():
    # une seule transaction : si une étape échoue, tout est annulé
    with engine.begin() as con:
        clients = lire(con, "clients")
        magasins = lire(con, "magasins")
        produits = lire(con, "produits")
        fournisseurs = lire(con, "fournisseurs")
        ventes = lire(con, "ventes")
        lignes = lire(con, "lignes_ventes")
        stocks = lire(con, "stocks")

        con.execute(text("""TRUNCATE sid_data.fait_ventes, sid_data.fait_stocks,
            sid_data.dim_date, sid_data.dim_client, sid_data.dim_magasin,
            sid_data.dim_produit RESTART IDENTITY"""))

        # 1. dimensions
        charger(con, construire_dim_date(ventes, stocks), "dim_date")
        charger_dim_client(con, clients, ventes)
        charger(con, magasins, "dim_magasin")
        charger(con, construire_dim_produit(produits, fournisseurs), "dim_produit")

        # 2. on relit les identifiants créés par Postgres
        ids_clients = lire(con, "dim_client", "sid_data").set_index("code_client")["id_client"]
        ids_magasins = lire(con, "dim_magasin", "sid_data").set_index("code_magasin")["id_magasin"]
        dim_produit = lire(con, "dim_produit", "sid_data")

        # 3. faits
        fait_ventes = construire_fait_ventes(lignes, ventes, ids_clients, ids_magasins, dim_produit)
        verifier("fait_ventes", len(lignes), len(fait_ventes))
        charger(con, fait_ventes, "fait_ventes")

        fait_stocks = construire_fait_stocks(stocks, ids_magasins, dim_produit)
        verifier("fait_stocks", len(stocks), len(fait_stocks))
        charger(con, fait_stocks, "fait_stocks")


if __name__ == "__main__":
    main()
