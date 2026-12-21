# Audit de qualité (new_data)

## clients
- 500 lignes
- doublons : 0 exacts, 0 sur la clé ['code_client']
- `sexe` : 2 vides (0.4%)
- `telephone` : 22 vides (4.4%)
- `date_naissance` : 1 format(s) ['9999-99-99']
- `date_inscription` : 1 format(s) ['9999-99-99']

## produits
- 120 lignes
- doublons : 0 exacts, 0 sur la clé ['code_produit']
- `unite_mesure` : 1 vides (0.8%)
- `prix_achat` : 6 vides (5.0%)
- `code_fournisseur` : 7 vides (5.8%)
- `prix_achat` : 0 non numériques [], 0 négatifs, 0 à zéro
- `prix_vente` : 0 non numériques [], 0 négatifs, 0 à zéro
- `date_creation` : 1 format(s) ['9999-99-99']
- prix d'achat ≥ prix de vente : 26

## ventes
- 1764 lignes
- doublons : 0 exacts, 0 sur la clé ['numero_vente']
- `code_client` : 604 vides (34.2%)
- `date_vente` : 1 format(s) ['9999-99-99']

## lignes_ventes
- 3934 lignes
- doublons : 0 exacts, 0 sur la clé ['numero_vente', 'code_produit']
- `quantite` : 0 non numériques [], 0 négatifs, 0 à zéro
- `prix_unitaire` : 0 non numériques [], 0 négatifs, 0 à zéro
- `remise` : 0 non numériques [], 0 négatifs, 1897 à zéro
- `montant_ligne` : 0 non numériques [], 0 négatifs, 0 à zéro
- `remise` hors [0 ; 1] : 0

## magasins
- 8 lignes
- doublons : 0 exacts, 0 sur la clé ['code_magasin']
- `date_ouverture` : 1 format(s) ['9999-99-99']

## fournisseurs
- 40 lignes
- doublons : 0 exacts, 0 sur la clé ['code_fournisseur']
- `telephone` : 1 vides (2.5%)

## stocks
- 407 lignes
- doublons : 0 exacts, 1 sur la clé ['code_magasin', 'code_produit', 'date_inventaire']
- `date_inventaire` : 1 format(s) ['9999-99-99']
- `quantite_stock` : 0 non numériques [], 0 négatifs, 1 à zéro
- `stock_minimum` : 0 non numériques [], 0 négatifs, 0 à zéro
- `stock_maximum` : 0 non numériques [], 0 négatifs, 0 à zéro
- stock_minimum > stock_maximum : 0

## Intégrité référentielle
- ventes.code_client → clients : 562 orphelins ['CLI00509', 'CLI00503', 'CLI00506', 'CLI00510', 'CLI00502']
- ventes.code_magasin → magasins : 0 orphelins []
- lignes_ventes.numero_vente → ventes : 0 orphelins []
- lignes_ventes.code_produit → produits : 0 orphelins []
- produits.code_fournisseur → fournisseurs : 0 orphelins []
- stocks.code_magasin → magasins : 0 orphelins []
- stocks.code_produit → produits : 0 orphelins []
