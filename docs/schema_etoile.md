# Schéma en étoile (`sid_data`)

```mermaid
erDiagram
    dim_date ||--o{ fait_ventes : "id_date"
    dim_client ||--o{ fait_ventes : "id_client"
    dim_magasin ||--o{ fait_ventes : "id_magasin"
    dim_produit ||--o{ fait_ventes : "id_produit"
    dim_date ||--o{ fait_stocks : "id_date"
    dim_magasin ||--o{ fait_stocks : "id_magasin"
    dim_produit ||--o{ fait_stocks : "id_produit"

    fait_ventes {
        varchar id_ligne PK
        varchar numero_vente
        int id_date FK
        int id_client FK
        int id_magasin FK
        int id_produit FK
        varchar mode_paiement
        varchar statut_vente
        numeric quantite
        numeric prix_unitaire
        numeric remise
        numeric montant_brut
        numeric montant_net
    }
    fait_stocks {
        varchar id_stock PK
        int id_date FK
        int id_magasin FK
        int id_produit FK
        int quantite_stock
        int stock_minimum
    }
    dim_date {
        int id_date PK
        date date_complete
        char date_fr
        smallint jour
        smallint mois
        varchar nom_mois
        smallint trimestre
        smallint annee
        varchar jour_semaine
        boolean est_weekend
    }
    dim_client {
        int id_client PK
        varchar code_client
        varchar nom
        varchar prenom
        char sexe
        date date_naissance
        varchar ville
        date date_inscription
        boolean est_reference
    }
    dim_magasin {
        int id_magasin PK
        varchar code_magasin
        varchar nom_magasin
        varchar ville
        varchar region
        date date_ouverture
    }
    dim_produit {
        int id_produit PK
        varchar code_produit
        varchar libelle_produit
        varchar categorie
        varchar marque
        varchar unite_mesure
        numeric prix_achat
        numeric prix_vente
        varchar code_fournisseur
        varchar nom_fournisseur
        date date_debut
        date date_fin
        boolean est_courant
    }
```

## Granularité

- `fait_ventes` : une ligne = une ligne de ticket (un produit vendu dans une vente). C'est le niveau le plus fin des données sources. Avec une ligne par vente, nous n'aurions pas pu calculer le CA par produit ou par catégorie.
- `fait_stocks` : une ligne = un relevé pour un produit, un magasin et une date. Une contrainte `UNIQUE` sur ces trois colonnes garantit ce grain.

## Choix de modélisation

- **Clés de substitution** : chaque dimension (sauf `dim_date`) a un identifiant généré par PostgreSQL. Le code d'origine est conservé à côté.
- **Clients inconnus** : les ventes sans client pointent vers le membre `id_client = -1` (« Client inconnu »). Les codes CLI00501 à CLI00510, absents du fichier clients, ont leur propre ligne avec `est_reference = FALSE`. Aucune vente ne disparaît donc dans les jointures.
- **Fournisseur dénormalisé** : son code et son nom sont directement dans `dim_produit`, ce qui évite une jointure.
- **Historique des produits (SCD2)** : `date_debut`, `date_fin` et `est_courant` permettent de garder plusieurs versions d'un produit, par exemple quand son prix change. Pour l'instant chaque produit a une seule version, car les fichiers sources ne contiennent pas l'historique.
- **Ventes annulées** : elles sont conservées avec leur statut, et seront exclues au moment de calculer le chiffre d'affaires.
