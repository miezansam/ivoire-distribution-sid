import json
from datetime import datetime
import pandas as pd
from regles import nettoyer_texte, en_date, en_nombre, corriger_email, normaliser_sexe, normaliser_paiement, normaliser_statut, en_remise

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
    rejets = creer_rejets(brut.loc[df[dup].index], "clients", "code_client", "doublon code_client : version plus ancienne")
    df = df[~dup]
    print(f"clients : {nb_lu} lus, {nb_doublons} doublons exacts retirés, {len(df)} gardés, {len(rejets)} rejetés")
    return df, rejets

UNITES = {"litre": "litre", "l": "litre", "unité": "unité", "unite": "unité",
          "pcs": "unité", "kg": "kg", "carton": "carton", "paquet": "paquet"}

def transformer_produits(brut, codes_fournisseurs):
    df = brut.copy()
    nb_lu = len(df)

    # 1. doublons exacts
    df = df.drop(columns=["date_chargement"])
    avant = len(df)
    df = df.drop_duplicates()
    nb_doublons = avant - len(df)

    # 2. nettoyage
    for col in df.columns:
        df[col] = df[col].map(nettoyer_texte)
    df["categorie"] = df["categorie"].str.capitalize()
    df["unite_mesure"] = df["unite_mesure"].str.lower().map(UNITES)
    df["prix_achat"] = df["prix_achat"].map(en_nombre)
    df["prix_vente"] = df["prix_vente"].map(en_nombre)
    df["date_creation"] = df["date_creation"].map(en_date)

    # 3. prix d'achat négatif : on vide la colonne, on garde le produit
    nb_prix_neg = (df["prix_achat"] < 0).sum()
    df.loc[df["prix_achat"] < 0, "prix_achat"] = None

    # 4. fournisseur inexistant (FOU999) : on vide le lien
    inconnu = ~df["code_fournisseur"].isin(codes_fournisseurs)
    nb_fou_inconnu = inconnu.sum()
    df.loc[inconnu, "code_fournisseur"] = None

    # 5. marge négative : on garde mais on compte (cas à signaler)
    nb_marge_neg = (df["prix_achat"] >= df["prix_vente"]).sum()

    # 6. doublons sur la clé
    dup = df.duplicated("code_produit", keep=False)
    rejets = creer_rejets(brut.loc[df[dup].index], "produits", "code_produit", "doublon code_produit avec contenu différent")
    df = df[~dup]

    print(f"produits : {nb_lu} lus, {nb_doublons} doublons exacts, {nb_prix_neg} prix_achat négatifs vidés, "
          f"{nb_fou_inconnu} fournisseurs inconnus vidés, {nb_marge_neg} achat >= vente, "
          f"{len(df)} gardés, {len(rejets)} rejetés")
    return df, rejets

def transformer_fournisseurs(brut):
    df = brut.copy()
    nb_lu = len(df)

    # 1. doublons exacts
    df = df.drop(columns=["date_chargement"])
    avant = len(df)
    df = df.drop_duplicates()
    nb_doublons = avant - len(df)

    # 2. nettoyage
    for col in df.columns:
        df[col] = df[col].map(nettoyer_texte)
    df["ville"] = df["ville"].str.title()
    df["email"] = df["email"].map(corriger_email)

    # 3. doublons sur la clé : pas de date pour choisir, on rejette
    dup = df.duplicated("code_fournisseur", keep=False)
    rejets = creer_rejets(brut.loc[df[dup].index], "fournisseurs", "code_fournisseur",
                          "doublon code_fournisseur avec contenu différent")
    df = df[~dup]

    print(f"fournisseurs : {nb_lu} lus, {nb_doublons} doublons exacts retirés, "
          f"{len(df)} gardés, {len(rejets)} rejetés")
    return df, rejets

# Découpage officiel en 14 districts (2011). Abidjan et Yamoussoukro sont des districts autonomes.
DISTRICTS = {
    "Abidjan": "Abidjan", "Yamoussoukro": "Yamoussoukro",
    "Bouaké": "Vallée du Bandama", "Korhogo": "Savanes",
    "San-Pédro": "Bas-Sassandra", "Man": "Montagnes",
    "Daloa": "Sassandra-Marahoué", "Abengourou": "Comoé",
}

def transformer_magasins(brut):
    df = brut.copy()
    nb_lu = len(df)

    # 1. doublons exacts
    df = df.drop(columns=["date_chargement"])
    avant = len(df)
    df = df.drop_duplicates()
    nb_doublons = avant - len(df)

    # 2. nettoyage
    for col in df.columns:
        df[col] = df[col].map(nettoyer_texte)
    df["ville"] = df["ville"].str.title()
    df["date_ouverture"] = df["date_ouverture"].map(en_date)

    # 3. région recalculée depuis la ville (référentiel officiel)
    nb_region_corrigee = (df["region"] != df["ville"].map(DISTRICTS)).sum()
    df["region"] = df["ville"].map(DISTRICTS)   # ville absente du référentiel -> NULL

    # 4. doublons sur la clé
    dup = df.duplicated("code_magasin", keep=False)
    rejets = creer_rejets(brut.loc[df[dup].index], "magasins", "code_magasin", "doublon code_magasin avec contenu différent")
    df = df[~dup]

    print(f"magasins : {nb_lu} lus, {nb_doublons} doublons exacts, "
          f"{nb_region_corrigee} régions recalculées, {len(df)} gardés, {len(rejets)} rejetés")
    return df, rejets

def transformer_ventes(brut, codes_magasins):
    df = brut.copy()
    nb_lu = len(df)

    # 1. doublons exacts
    df = df.drop(columns=["date_chargement"])
    avant = len(df)
    df = df.drop_duplicates()
    nb_doublons = avant - len(df)

    # 2. nettoyage
    for col in df.columns:
        df[col] = df[col].map(nettoyer_texte)
    df["date_vente"] = df["date_vente"].map(en_date)
    df["mode_paiement"] = df["mode_paiement"].map(normaliser_paiement)
    df["statut_vente"] = df["statut_vente"].map(normaliser_statut)

    # 3. rejets (une règle à la fois, avec son motif)
    liste_rejets = []

    r = df["date_vente"].isna()
    liste_rejets.append(creer_rejets(brut.loc[df[r].index], "ventes", "numero_vente", "date impossible"))
    df = df[~r]

    r = ~df["code_magasin"].isin(codes_magasins)
    liste_rejets.append(creer_rejets(brut.loc[df[r].index], "ventes", "numero_vente", "magasin inexistant"))
    df = df[~r]

    r = df.duplicated("numero_vente", keep=False)
    liste_rejets.append(creer_rejets(brut.loc[df[r].index], "ventes", "numero_vente", "doublon numero_vente avec contenu différent"))
    df = df[~r]

    rejets = pd.concat(liste_rejets, ignore_index=True)

    # 4. clients : on garde (vide = client inconnu, CLI005xx = non référencé)
    nb_sans_client = df["code_client"].isna().sum()

    print(f"ventes : {nb_lu} lus, {nb_doublons} doublons exacts, {nb_sans_client} sans client, "
          f"{len(df)} gardés, {len(rejets)} rejetés")
    return df, rejets

def transformer_lignes_ventes(brut, numeros_ventes, codes_produits):
    df = brut.copy()
    nb_lu = len(df)

    # 1. doublons exacts
    df = df.drop(columns=["date_chargement"])
    avant = len(df)
    df = df.drop_duplicates()
    nb_doublons = avant - len(df)

    # 2. nettoyage
    for col in df.columns:
        df[col] = df[col].map(nettoyer_texte)
    df["quantite"] = df["quantite"].map(en_nombre)
    df["prix_unitaire"] = df["prix_unitaire"].map(en_nombre)
    df["remise"] = df["remise"].map(en_remise)

    # 3. rejets, une règle à la fois
    liste_rejets = []
    regles_rejet = [
        ("quantité manquante ou illisible", lambda d: d["quantite"].isna()),
        ("quantité nulle",                  lambda d: d["quantite"] == 0),
        ("quantité négative",               lambda d: d["quantite"] < 0),
        ("prix unitaire invalide",          lambda d: d["prix_unitaire"].isna() | (d["prix_unitaire"] <= 0)),
        ("remise invalide",                 lambda d: d["remise"].isna()),
        ("vente inexistante ou rejetée",    lambda d: ~d["numero_vente"].isin(numeros_ventes)),
        ("produit inexistant",              lambda d: ~d["code_produit"].isin(codes_produits)),
        ("doublon (vente, produit)",        lambda d: d.duplicated(["numero_vente", "code_produit"], keep=False)),
    ]
    for motif, condition in regles_rejet:
        r = condition(df)
        liste_rejets.append(creer_rejets(brut.loc[df[r].index], "lignes_ventes", "id_ligne", motif))
        df = df[~r]
    rejets = pd.concat(liste_rejets, ignore_index=True)

    # 4. montant recalculé (on ne fait pas confiance au montant source)
    df["montant_ligne"] = (df["quantite"] * df["prix_unitaire"] * (1 - df["remise"])).round(2)

    print(f"lignes_ventes : {nb_lu} lus, {nb_doublons} doublons exacts, "
          f"{len(df)} gardés, {len(rejets)} rejetés")
    return df, rejets

def transformer_stocks(brut, codes_magasins, codes_produits):
    df = brut.copy()
    nb_lu = len(df)

    # 1. doublons exacts
    df = df.drop(columns=["date_chargement"])
    avant = len(df)
    df = df.drop_duplicates()
    nb_doublons = avant - len(df)

    # 2. nettoyage
    for col in df.columns:
        df[col] = df[col].map(nettoyer_texte)
    df["date_inventaire"] = df["date_inventaire"].map(en_date)
    for col in ["quantite_stock", "stock_minimum", "stock_maximum"]:
        df[col] = df[col].map(en_nombre)

    # 3. rejets, une règle à la fois
    liste_rejets = []
    regles_rejet = [
        ("date impossible",                 lambda d: d["date_inventaire"].isna()),
        ("quantité manquante ou illisible", lambda d: d["quantite_stock"].isna()),
        ("quantité négative",               lambda d: d["quantite_stock"] < 0),
        ("magasin inexistant",              lambda d: ~d["code_magasin"].isin(codes_magasins)),
        ("produit inexistant",              lambda d: ~d["code_produit"].isin(codes_produits)),
        ("doublon id_stock",                lambda d: d.duplicated("id_stock", keep=False)),
        ("doublon (magasin, produit, date)", lambda d: d.duplicated(["code_magasin", "code_produit", "date_inventaire"], keep=False)),
    ]
    for motif, condition in regles_rejet:
        r = condition(df)
        liste_rejets.append(creer_rejets(brut.loc[df[r].index], "stocks", "id_stock", motif))
        df = df[~r]
    rejets = pd.concat(liste_rejets, ignore_index=True)

    # 4. seuils incohérents : on garde, on signale
    nb_seuils = (df["stock_minimum"] > df["stock_maximum"]).sum()

    print(f"stocks : {nb_lu} lus, {nb_doublons} doublons exacts, {nb_seuils} min > max, "
          f"{len(df)} gardés, {len(rejets)} rejetés")
    return df, rejets

if __name__ == "__main__":
    from config import engine
    brut = pd.read_sql("SELECT * FROM old_data.clients", engine)
    propre, rejets = transformer_clients(brut)
    codes_fou = pd.read_sql("SELECT code_fournisseur FROM old_data.fournisseurs", engine)["code_fournisseur"].str.strip()
    propre_p, rejets_p = transformer_produits(pd.read_sql("SELECT * FROM old_data.produits", engine), codes_fou)
    propre_f, rejets_f = transformer_fournisseurs(pd.read_sql("SELECT * FROM old_data.fournisseurs", engine))
    propre_m, rejets_m = transformer_magasins(pd.read_sql("SELECT * FROM old_data.magasins", engine))
    propre_v, rejets_v = transformer_ventes(pd.read_sql("SELECT * FROM old_data.ventes", engine), propre_m["code_magasin"])
    propre_l, rejets_l = transformer_lignes_ventes(pd.read_sql("SELECT * FROM old_data.lignes_ventes", engine),
    propre_v["numero_vente"], propre_p["code_produit"])
    propre_s, rejets_s = transformer_stocks(pd.read_sql("SELECT * FROM old_data.stocks", engine),
    propre_m["code_magasin"], propre_p["code_produit"])
