import json
from datetime import datetime
import pandas as pd
from regles import nettoyer_texte, en_date, corriger_email, normaliser_sexe

def creer_rejets(df, table, cle, motif):
    """transforme des lignes brutes en lignes de la table rejets"""
    return pd.DataFrame({
        "table_source": table,
        "cle_source": df[cle].values,
        "motif": motif,
        "donnees_brutes": [json.dumps(r, ensure_ascii=False, default=str) for r in df.to_dict("records")],
        "date_execution": datetime.now(),
    })

def transformer_clients(brut):
    df = brut.copy()
    nb_lu = len(df)

    # 1. doublons exacts : on en garde un
    df = df.drop(columns=["date_chargement"])
    avant = len(df)
    df = df.drop_duplicates()
    nb_doublons = avant - len(df)

    # 2. nettoyage colonne par colonne
    for col in df.columns:
        df[col] = df[col].map(nettoyer_texte)
    df["nom"] = df["nom"].str.upper()
    df["prenom"] = df["prenom"].str.title()
    df["ville"] = df["ville"].str.title()
    df["sexe"] = df["sexe"].map(normaliser_sexe)
    df["email"] = df["email"].map(corriger_email)
    df["date_naissance"] = df["date_naissance"].map(en_date)
    df["date_inscription"] = df["date_inscription"].map(en_date)

    # 3. doublons sur la clé : on garde la version la plus récente
    df = df.sort_values("date_inscription")
    dup = df.duplicated("code_client", keep="last")   # True sur les anciennes versions
    rejets = creer_rejets(df[dup], "clients", "code_client", "doublon code_client : version plus ancienne")
    df = df[~dup]
    print(f"clients : {nb_lu} lus, {nb_doublons} doublons exacts retirés, {len(df)} gardés, {len(rejets)} rejetés")
    return df, rejets

if __name__ == "__main__":
    from config import engine
    brut = pd.read_sql("SELECT * FROM old_data.clients", engine)
    propre, rejets = transformer_clients(brut)
    print(propre.head())
    print(rejets[["cle_source", "motif"]])