import sys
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


def charger_dim_date(con, ventes, stocks):
    dates = construire_dim_date(ventes, stocks)
    deja = lire(con, "dim_date", "sid_data")["id_date"]
    charger(con, dates[~dates["id_date"].isin(deja)], "dim_date")


def executer(con, titre, requete):
    n = con.execute(text(requete)).rowcount
    print(f"{titre:35} {n:>5}")


def mettre_a_jour_clients(con):
    # membre -1 : accueille les ventes sans code client
    con.execute(text("""
        INSERT INTO sid_data.dim_client (id_client, code_client, nom, est_reference)
        VALUES (-1, 'INCONNU', 'Client inconnu', FALSE)
        ON CONFLICT (code_client) DO NOTHING"""))

    # un client déjà connu est mis à jour, un nouveau est ajouté
    executer(con, "clients ajoutés ou mis à jour", """
        INSERT INTO sid_data.dim_client
            (code_client, nom, prenom, sexe, date_naissance, ville, date_inscription, est_reference)
        SELECT code_client, nom, prenom, sexe, date_naissance, ville, date_inscription, TRUE
        FROM new_data.clients
        ON CONFLICT (code_client) DO UPDATE SET
            nom = EXCLUDED.nom, prenom = EXCLUDED.prenom, sexe = EXCLUDED.sexe,
            date_naissance = EXCLUDED.date_naissance, ville = EXCLUDED.ville,
            date_inscription = EXCLUDED.date_inscription, est_reference = TRUE""")

    # codes présents dans les ventes mais absents du fichier clients
    executer(con, "clients non référencés ajoutés", """
        INSERT INTO sid_data.dim_client (code_client, nom, est_reference)
        SELECT DISTINCT code_client, 'Client non référencé', FALSE
        FROM new_data.ventes
        WHERE code_client IS NOT NULL
        ON CONFLICT (code_client) DO NOTHING""")


def mettre_a_jour_magasins(con):
    executer(con, "magasins ajoutés ou mis à jour", """
        INSERT INTO sid_data.dim_magasin (code_magasin, nom_magasin, ville, region, date_ouverture)
        SELECT code_magasin, nom_magasin, ville, region, date_ouverture
        FROM new_data.magasins
        ON CONFLICT (code_magasin) DO UPDATE SET
            nom_magasin = EXCLUDED.nom_magasin, ville = EXCLUDED.ville,
            region = EXCLUDED.region, date_ouverture = EXCLUDED.date_ouverture""")


def mettre_a_jour_produits(con):
    """SCD2 : un changement de prix, de catégorie ou de fournisseur crée une nouvelle version"""
    # 1. on ferme la version courante des produits qui ont changé
    # IS DISTINCT FROM compare aussi les NULL, contrairement à <>
    executer(con, "produits : versions fermées", """
        UPDATE sid_data.dim_produit d
        SET date_fin = CURRENT_DATE - 1, est_courant = FALSE
        FROM new_data.produits p
        WHERE d.code_produit = p.code_produit
          AND d.est_courant
          AND d.date_debut < CURRENT_DATE
          AND (d.prix_achat, d.prix_vente, d.categorie, d.code_fournisseur)
              IS DISTINCT FROM (p.prix_achat, p.prix_vente, p.categorie, p.code_fournisseur)""")

    # 2. les autres colonnes sont corrigées sans créer de version
    # (une version ouverte aujourd'hui est aussi corrigée sur place)
    con.execute(text("""
        UPDATE sid_data.dim_produit d
        SET libelle_produit = p.libelle_produit, marque = p.marque,
            unite_mesure = p.unite_mesure, categorie = p.categorie,
            prix_achat = p.prix_achat, prix_vente = p.prix_vente,
            code_fournisseur = p.code_fournisseur, nom_fournisseur = f.raison_sociale
        FROM new_data.produits p
        LEFT JOIN new_data.fournisseurs f ON f.code_fournisseur = p.code_fournisseur
        WHERE d.code_produit = p.code_produit AND d.est_courant"""))

    # 3. on ouvre une version pour les produits qui n'en ont plus de courante
    # première version : date ancienne pour couvrir toutes les ventes passées
    executer(con, "produits : versions ouvertes", """
        INSERT INTO sid_data.dim_produit
            (code_produit, libelle_produit, categorie, marque, unite_mesure, prix_achat,
             prix_vente, code_fournisseur, nom_fournisseur, date_debut)
        SELECT p.code_produit, p.libelle_produit, p.categorie, p.marque, p.unite_mesure,
               p.prix_achat, p.prix_vente, p.code_fournisseur, f.raison_sociale,
               CASE WHEN EXISTS (SELECT 1 FROM sid_data.dim_produit a
                                 WHERE a.code_produit = p.code_produit)
                    THEN CURRENT_DATE ELSE DATE '1900-01-01' END
        FROM new_data.produits p
        LEFT JOIN new_data.fournisseurs f ON f.code_fournisseur = p.code_fournisseur
        WHERE NOT EXISTS (SELECT 1 FROM sid_data.dim_produit d
                          WHERE d.code_produit = p.code_produit AND d.est_courant)""")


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


def seulement_nouvelles(con, df, table, cle):
    """chargement incrémental : on retire les lignes déjà présentes dans l'entrepôt"""
    deja = pd.read_sql(text(f"SELECT {cle} FROM sid_data.{table}"), con)[cle]
    return df[~df[cle].isin(deja)]


def vider(con):
    con.execute(text("""TRUNCATE sid_data.fait_ventes, sid_data.fait_stocks,
        sid_data.dim_date, sid_data.dim_client, sid_data.dim_magasin,
        sid_data.dim_produit RESTART IDENTITY"""))
    print("rechargement complet : entrepôt vidé, historique des produits compris")


def main():
    # une seule transaction : si une étape échoue, tout est annulé
    with engine.begin() as con:
        if "--complet" in sys.argv:
            vider(con)

        ventes = lire(con, "ventes")
        lignes = lire(con, "lignes_ventes")
        stocks = lire(con, "stocks")

        # 1. dimensions
        charger_dim_date(con, ventes, stocks)
        mettre_a_jour_clients(con)
        mettre_a_jour_magasins(con)
        mettre_a_jour_produits(con)

        # 2. on relit les identifiants créés par Postgres
        ids_clients = lire(con, "dim_client", "sid_data").set_index("code_client")["id_client"]
        ids_magasins = lire(con, "dim_magasin", "sid_data").set_index("code_magasin")["id_magasin"]
        dim_produit = lire(con, "dim_produit", "sid_data")

        # 3. faits : on n'ajoute que les nouvelles lignes
        nouvelles = seulement_nouvelles(con, lignes, "fait_ventes", "id_ligne")
        fait_ventes = construire_fait_ventes(nouvelles, ventes, ids_clients, ids_magasins, dim_produit)
        verifier("fait_ventes", len(nouvelles), len(fait_ventes))
        charger(con, fait_ventes, "fait_ventes")

        # une vente EN COURS peut devenir VALIDEE ou ANNULEE après son chargement
        executer(con, "ventes : statuts mis à jour", """
            UPDATE sid_data.fait_ventes f
            SET statut_vente = v.statut_vente
            FROM new_data.ventes v
            WHERE v.numero_vente = f.numero_vente
              AND v.statut_vente IS DISTINCT FROM f.statut_vente""")

        nouveaux = seulement_nouvelles(con, stocks, "fait_stocks", "id_stock")
        fait_stocks = construire_fait_stocks(nouveaux, ids_magasins, dim_produit)
        verifier("fait_stocks", len(nouveaux), len(fait_stocks))
        charger(con, fait_stocks, "fait_stocks")

    # utilisé par main.py pour le journal
    return len(fait_ventes) + len(fait_stocks)


if __name__ == "__main__":
    main()
