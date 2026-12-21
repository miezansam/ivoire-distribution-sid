CREATE SCHEMA IF NOT EXISTS new_data;

CREATE TABLE IF NOT EXISTS new_data.fournisseurs (
    code_fournisseur VARCHAR(10) PRIMARY KEY,
    raison_sociale   VARCHAR(150),
    ville            VARCHAR(80),
    telephone        VARCHAR(30),
    email            VARCHAR(150)
);

CREATE TABLE IF NOT EXISTS new_data.clients (
    code_client      VARCHAR(10) PRIMARY KEY,
    nom              VARCHAR(80),
    prenom           VARCHAR(80),
    sexe             CHAR(1),
    date_naissance   DATE,
    telephone        VARCHAR(30),
    email            VARCHAR(150),
    ville            VARCHAR(80),
    date_inscription DATE
);

CREATE TABLE IF NOT EXISTS new_data.produits (
    code_produit     VARCHAR(10) PRIMARY KEY,
    libelle_produit  VARCHAR(150),
    categorie        VARCHAR(80),
    marque           VARCHAR(80),
    unite_mesure     VARCHAR(20),
    prix_achat       NUMERIC(12,2),
    prix_vente       NUMERIC(12,2),
    date_creation    DATE,
    code_fournisseur VARCHAR(10)
);

CREATE TABLE IF NOT EXISTS new_data.magasins (
    code_magasin   VARCHAR(10) PRIMARY KEY,
    nom_magasin    VARCHAR(100),
    ville          VARCHAR(80),
    region         VARCHAR(80),
    date_ouverture DATE
);

CREATE TABLE IF NOT EXISTS new_data.ventes (
    numero_vente  VARCHAR(20) PRIMARY KEY,
    date_vente    DATE NOT NULL,
    code_magasin  VARCHAR(10) NOT NULL,
    code_client   VARCHAR(10),
    mode_paiement VARCHAR(30),
    statut_vente  VARCHAR(20),
    caisse        VARCHAR(20)
);

CREATE TABLE IF NOT EXISTS new_data.lignes_ventes (
    id_ligne      VARCHAR(20) PRIMARY KEY,
    numero_vente  VARCHAR(20) NOT NULL,
    code_produit  VARCHAR(10) NOT NULL,
    quantite      NUMERIC(10,2) CHECK (quantite > 0),
    prix_unitaire NUMERIC(12,2),
    remise        NUMERIC(5,4) CHECK (remise BETWEEN 0 AND 1),
    montant_ligne NUMERIC(14,2)
);

CREATE TABLE IF NOT EXISTS new_data.stocks (
    id_stock        VARCHAR(20) PRIMARY KEY,
    date_inventaire DATE,
    code_magasin    VARCHAR(10) NOT NULL,
    code_produit    VARCHAR(10) NOT NULL,
    quantite_stock  INTEGER CHECK (quantite_stock >= 0),
    stock_minimum   INTEGER,
    stock_maximum   INTEGER
);

CREATE TABLE IF NOT EXISTS new_data.rejets (
    id             SERIAL PRIMARY KEY,
    table_source   VARCHAR(30),
    cle_source     VARCHAR(30),
    motif          VARCHAR(100),
    donnees_brutes TEXT,
    date_execution TIMESTAMP
);

CREATE TABLE IF NOT EXISTS new_data.etl_log (
    id              SERIAL PRIMARY KEY,
    execution       TIMESTAMP NOT NULL,   -- identique pour toutes les etapes d'un lancement
    etape           VARCHAR(30) NOT NULL,
    debut           TIMESTAMP NOT NULL,
    fin             TIMESTAMP NOT NULL,
    lignes_lues     INTEGER,
    lignes_chargees INTEGER,
    lignes_rejetees INTEGER,
    statut          VARCHAR(10) NOT NULL,
    message         TEXT
);