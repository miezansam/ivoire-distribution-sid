# Règles de nettoyage

Ce document liste les problèmes trouvés pendant l'audit (étape 2) et ce qu'on décide d'en faire.
On a suivi une règle simple :

- **Corriger** quand on est sûr de la bonne valeur.
- **Rejeter** quand on devrait deviner. La ligne part dans la table `rejets`, avec la table d'origine et le motif.
- **Mettre à NULL** une seule colonne quand elle est fausse mais que le reste de la ligne est bon.

Les doublons exacts sont simplement retirés (on en garde un) et comptés dans le rapport.

## Règles générales (toutes les tables)

| Problème | Action | Justification |
|---|---|---|
| Espaces en début ou fin de texte | Corriger (`strip`) | Même valeur, seule l'écriture change |
| Casse différente (`ABIDJAN`, `abidjan`) | Corriger (casse homogène) | Même valeur |
| Doublons exacts | Supprimer les copies, en garder une | Ligne identique, aucune info perdue |
| Nombres avec virgule (`3,5`) | Corriger (`3.5`) | Écriture française, valeur certaine |
| Nombres écrits en lettres (`deux`, `vingt`) | Corriger (`2`, `20`) | Valeur certaine |
| Plusieurs formats de date | Corriger (format unique AAAA-MM-JJ) | La date est la même |

## clients

| Problème | Action | Justification |
|---|---|---|
| Sexe en 6 variantes (M, m, Homme, F, Femme, X) | Corriger vers M / F, `X` à NULL | M/Homme et F/Femme sont certains, X ne veut rien dire |
| Doublons sur `code_client` avec ville différente | Garder la version la plus récente (sinon rejeter) | On ne peut pas savoir laquelle est juste |
| Téléphone vide | Laisser NULL | Info facultative, le client reste valable |
| Email avec un espace à la place du `@` | Corriger | Le `@` a clairement sauté |
| Email encore invalide après correction | NULL | Le reste de la fiche est bon |

## produits

| Problème | Action | Justification |
|---|---|---|
| Catégorie sale (casse, espaces) | Corriger | Même catégorie |
| Unité en plusieurs écritures (litre/L, unité/pcs) | Corriger (litre, unité, kg, carton, paquet) | Même unité |
| Unité de mesure vide | NULL | Le produit reste utilisable |
| `prix_achat` négatif | `prix_achat` à NULL | Rejeter le produit casserait ses lignes de ventes |
| `prix_achat` >= `prix_vente` | Garder, signaler dans le rapport | Peut être une promo, on ne peut pas trancher |
| Libellé incohérent avec la catégorie (Pâtes en Boissons) | Garder, signaler | Décision métier : on ne sait pas lequel des deux est faux |

## ventes

| Problème | Action | Justification |
|---|---|---|
| `code_client` vide (623) | Garder, rattacher à « Client inconnu » | La vente est réelle, le CA doit rester juste |
| Client inexistant CLI00501 à CLI00510 (577) | Garder le code, membre « client non référencé » | On connaît le code, la fiche pourra arriver plus tard |
| Magasin `MAG99` | Rejeter (« magasin inexistant ») | Aucun code proche, impossible de deviner |
| `mode_paiement` en 14 écritures | Corriger vers les 4 modes | Même mode |
| Statut `VALIDEE` / `Validée` | Corriger (sans accent, majuscules) | Même statut |
| Date impossible (`31/02/2025`) | Rejeter (« date impossible ») | Le jour n'existe pas, on ne peut pas deviner la bonne date |
| Date `jj/mm/aaaa` | Lue jour/mois (format français) | Hypothèse cohérente avec les autres formats |
| Vente `ANNULEE` | Garder, exclure du chiffre d'affaires | Ce n'est pas une erreur ; utile pour le taux d'annulation |
| Vente `EN COURS` | Garder, exclure du chiffre d'affaires | Elle peut encore être annulée, seules les ventes `VALIDEE` comptent |

## lignes_ventes

| Problème | Action | Justification |
|---|---|---|
| Quantité vide | Rejeter (« quantité manquante ») | On devrait inventer une valeur |
| Quantité à 0 (628) | Rejeter (« quantité nulle ») | Aucune vente réelle |
| Quantité négative (639) | Rejeter (« quantité négative ») | Retour ou erreur, on ne peut pas trancher |
| Remise en texte (`10%`, `0,1`) | Corriger (`0.1`) | Valeur certaine |
| Remise vide | 0 | Pas de remise renseignée = pas de remise |
| Remise hors [0 ; 1] ou illisible | Rejeter (« remise invalide ») | On ne sait pas ce que voulait dire la saisie |
| Ligne d'une vente rejetée | Rejeter (« vente inexistante ou rejetée ») | Intégrité référentielle en cascade |
| `montant_ligne` source | Recalculé : quantité × prix × (1 − remise) | On ne garde que des valeurs vérifiées |
| Produit `PRD9999` | Rejeter (« produit inexistant ») | Impossible de retrouver le produit |
| Doublons sur (vente, produit) non exacts | Rejeter | On ne sait pas quelle ligne est la bonne |

## magasins

| Problème | Action | Justification |
|---|---|---|
| `MAG02` en double exact | Garder une seule ligne | Même magasin |
| Ville en majuscules (`ABIDJAN`) | Corriger (casse) | Même ville |
| Région incohérente ou vide | Recalculer depuis la ville (référentiel des districts 2011) | La géographie est certaine ; hypothèse : la ville est juste |
| Nom de magasin incohérent avec la ville (Cocody à Bouaké) | Garder, signaler | Décision métier : on ne sait pas lequel est faux |

## fournisseurs

| Problème | Action | Justification |
|---|---|---|
| Doublon | Garder une seule ligne | Même fournisseur |
| Téléphone vide | NULL | Info facultative |
| Email avec `(at)` | Corriger en `@` | Valeur certaine |
| Produits liés à `FOU999` (7) | Garder le produit, fournisseur à NULL | Le produit se vend, seul le lien est faux |

## stocks

| Problème | Action | Justification |
|---|---|---|
| Quantité vide (195) | Rejeter | On devrait inventer |
| Quantité négative (192) | Rejeter | Un stock ne peut pas être négatif |
| Quantité en lettres (`vingt`) | Corriger (`20`) | Valeur certaine |
| Plusieurs formats de date | Corriger | La date est la même |
| Produit inexistant | Rejeter (« produit inexistant ») | Intégrité référentielle |
| Magasin `MAG77` (20) | Rejeter (« magasin inexistant ») | Impossible de deviner le magasin |
| Deux relevés pour le même magasin, produit et date, avec des seuils différents (STK000148, STK000742) | Rejeter les deux (« doublon (magasin, produit, date) ») | On ne sait pas quel seuil est le bon |
