import os
import pandas as pd
from config import engine

TABLES = {  # table : clé métier
    "clients": ["code_client"],
    "produits": ["code_produit"],
    "ventes": ["numero_vente"],
    "lignes_ventes": ["numero_vente", "code_produit"],
    "magasins": ["code_magasin"],
    "fournisseurs": ["code_fournisseur"],
    "stocks": ["code_magasin", "code_produit", "date_inventaire"],
}

# (table, colonne, table de référence, colonne de référence)
LIENS = [
    ("ventes", "code_client", "clients", "code_client"),
    ("ventes", "code_magasin", "magasins", "code_magasin"),
    ("lignes_ventes", "numero_vente", "ventes", "numero_vente"),
    ("lignes_ventes", "code_produit", "produits", "code_produit"),
    ("produits", "code_fournisseur", "fournisseurs", "code_fournisseur"),
    ("stocks", "code_magasin", "magasins", "code_magasin"),
    ("stocks", "code_produit", "produits", "code_produit"),
]

COLONNES_NUM = ("prix", "quantite", "remise", "stock", "montant")


def lire(schema, table):
    df = pd.read_sql(f"SELECT * FROM {schema}.{table}", engine)
    return df.drop(columns=["date_chargement"], errors="ignore")


def est_vide(s):
    return s.isna() | (s.astype(str) == "")


def vides(df):
    n = df.apply(est_vide).sum()
    return n[n > 0]

def doublons(df, cle):
    return df.duplicated().sum(), df.duplicated(subset=cle).sum()


def en_nombre(df, col):
    return pd.to_numeric(df[col], errors="coerce")


def non_numeriques(df, col):
    v = en_nombre(df, col)
    masque = v.isna() & ~est_vide(df[col])
    return masque.sum(), list(df.loc[masque, col].unique()[:5])

def negatifs(df, col):
    return (en_nombre(df, col) < 0).sum()


def zeros(df, col):
    return (en_nombre(df, col) == 0).sum()


def hors_bornes(df, col, mini, maxi):
    v = en_nombre(df, col)
    return ((v < mini) | (v > maxi)).sum()


def formats_dates(df, col):
    return (df[col].dropna().astype(str)
            .str.replace(r"\d", "9", regex=True)
            .value_counts())

def orphelins(df, col, ref, col_ref):
    masque = ~df[col].isin(ref[col_ref]) & ~est_vide(df[col])
    return masque.sum(), list(df.loc[masque, col].unique()[:5])

def auditer(schema="old_data", fichier="output/audit_avant.md"):
    data = {t: lire(schema, t) for t in TABLES}
    lignes = [f"# Audit de qualité ({schema})", ""]

    for t, cle in TABLES.items():
        df = data[t]
        exacts, sur_cle = doublons(df, cle)
        lignes += [f"## {t}", f"- {len(df)} lignes",
                   f"- doublons : {exacts} exacts, {sur_cle} sur la clé {cle}"]

        for col, n in vides(df).items():
            lignes.append(f"- `{col}` : {n} vides ({n / len(df):.1%})")

        for col in df.columns:
            if col.startswith(COLONNES_NUM):
                n, exemples = non_numeriques(df, col)
                lignes.append(f"- `{col}` : {n} non numériques {exemples}, "
                              f"{negatifs(df, col)} négatifs, {zeros(df, col)} à zéro")
            if col.startswith("date"):
                fmts = formats_dates(df, col)
                lignes.append(f"- `{col}` : {len(fmts)} format(s) {list(fmts.index)}")

        if t == "lignes_ventes":
            lignes.append(f"- `remise` hors [0 ; 1] : {hors_bornes(df, 'remise', 0, 1)}")
        if t == "produits":
            incoherents = (en_nombre(df, "prix_achat") >= en_nombre(df, "prix_vente")).sum()
            lignes.append(f"- prix d'achat ≥ prix de vente : {incoherents}")
        if t == "stocks":
            seuils = (en_nombre(df, "stock_minimum") > en_nombre(df, "stock_maximum")).sum()
            lignes.append(f"- stock_minimum > stock_maximum : {seuils}")
        lignes.append("")

    lignes.append("## Intégrité référentielle")
    for t, col, ref, col_ref in LIENS:
        n, exemples = orphelins(data[t], col, data[ref], col_ref)
        lignes.append(f"- {t}.{col} → {ref} : {n} orphelins {exemples}")
    
    os.makedirs(os.path.dirname(fichier) or ".", exist_ok=True)
    with open(fichier, "w", encoding="utf-8") as f:
        f.write("\n".join(lignes) + "\n")
    print(f"Audit écrit dans {fichier}")


if __name__ == "__main__":
    auditer()