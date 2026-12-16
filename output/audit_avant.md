# Audit de qualité (old_data)

## clients
- 512 lignes
- doublons : 10 exacts, 12 sur la clé ['code_client']
- `telephone` : 22 vides (4.3%)
- `date_naissance` : 1 format(s) ['9999-99-99']
- `date_inscription` : 1 format(s) ['9999-99-99']

## produits
- 125 lignes
- doublons : 5 exacts, 5 sur la clé ['code_produit']
- `unite_mesure` : 2 vides (1.6%)
- `prix_achat` : 0 non numériques [], 6 négatifs, 0 à zéro
- `prix_vente` : 10 non numériques ['12974,58', '38713,97', '35216,98', '40432,74', '33830,05'], 0 négatifs, 0 à zéro
- `date_creation` : 1 format(s) ['9999-99-99']
- prix d'achat ≥ prix de vente : 26

## ventes
- 1815 lignes
- doublons : 15 exacts, 15 sur la clé ['numero_vente']
- `code_client` : 623 vides (34.3%)
- `date_vente` : 4 format(s) ['99/99/9999', '9999-99-99', '9999/99/99', '99-99-9999']

## lignes_ventes
- 5413 lignes
- doublons : 25 exacts, 77 sur la clé ['numero_vente', 'code_produit']
- `quantite` : 15 vides (0.3%)
- `quantite` : 35 non numériques ['deux', '3,5'], 639 négatifs, 628 à zéro
- `prix_unitaire` : 14 non numériques ['20622,44', '38713,97', '58397,70', '11335,89', '14195,98'], 0 négatifs, 0 à zéro
- `remise` : 19 non numériques ['10%', '0,1'], 5 négatifs, 2662 à zéro
- `montant_ligne` : 0 non numériques [], 623 négatifs, 636 à zéro
- `remise` hors [0 ; 1] : 17

## magasins
- 9 lignes
- doublons : 1 exacts, 1 sur la clé ['code_magasin']
- `region` : 1 vides (11.1%)
- `date_ouverture` : 1 format(s) ['9999-99-99']

## fournisseurs
- 41 lignes
- doublons : 1 exacts, 1 sur la clé ['code_fournisseur']
- `telephone` : 1 vides (2.4%)

## stocks
- 810 lignes
- doublons : 10 exacts, 10 sur la clé ['code_magasin', 'code_produit', 'date_inventaire']
- `quantite_stock` : 195 vides (24.1%)
- `date_inventaire` : 4 format(s) ['9999/99/99', '9999-99-99', '99-99-9999', '99/99/9999']
- `quantite_stock` : 242 non numériques ['vingt'], 192 négatifs, 1 à zéro
- `stock_minimum` : 0 non numériques [], 0 négatifs, 0 à zéro
- `stock_maximum` : 0 non numériques [], 0 négatifs, 0 à zéro
- stock_minimum > stock_maximum : 0

## Intégrité référentielle
- ventes.code_client → clients : 577 orphelins ['CLI00509', 'CLI00503', 'CLI00506', 'CLI00510', 'CLI00502']
- ventes.code_magasin → magasins : 20 orphelins ['MAG99']
- lignes_ventes.numero_vente → ventes : 0 orphelins []
- lignes_ventes.code_produit → produits : 40 orphelins ['PRD9999']
- produits.code_fournisseur → fournisseurs : 7 orphelins ['FOU999']
- stocks.code_magasin → magasins : 20 orphelins ['MAG77']
- stocks.code_produit → produits : 0 orphelins []
