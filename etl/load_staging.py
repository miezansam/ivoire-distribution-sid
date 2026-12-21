from sqlalchemy import text
import pandas as pd
from config import engine
import transform as t


def lire(table):
    return pd.read_sql(f"SELECT * FROM old_data.{table}", engine)


def charger(df, table):
    with engine.begin() as con:
        con.execute(text(f"TRUNCATE new_data.{table} CASCADE"))
    df.to_sql(table, engine, schema="new_data", if_exists="append", index=False)
    print(f"{table:15} {len(df):>5} lignes chargées")


def main():
    rejets = []

    fournisseurs, r = t.transformer_fournisseurs(lire("fournisseurs"))
    rejets.append(r)
    clients, r = t.transformer_clients(lire("clients"))
    rejets.append(r)
    produits, r = t.transformer_produits(lire("produits"), set(fournisseurs["code_fournisseur"]))
    rejets.append(r)
    magasins, r = t.transformer_magasins(lire("magasins"))
    rejets.append(r)

    codes_produits = set(produits["code_produit"])
    codes_magasins = set(magasins["code_magasin"])

    ventes, r = t.transformer_ventes(lire("ventes"), codes_magasins)
    rejets.append(r)
    lignes, r = t.transformer_lignes_ventes(lire("lignes_ventes"), set(ventes["numero_vente"]), codes_produits)
    rejets.append(r)
    stocks, r = t.transformer_stocks(lire("stocks"), codes_magasins, codes_produits)
    rejets.append(r)

    tables = {
        "fournisseurs": fournisseurs, "clients": clients,
        "produits": produits, "magasins": magasins,
        "ventes": ventes, "lignes_ventes": lignes, "stocks": stocks,
        "rejets": pd.concat(rejets, ignore_index=True),
    }

    for nom, df in tables.items():
        charger(df, nom)


if __name__ == "__main__":
    main()