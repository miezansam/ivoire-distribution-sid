# IVOIRE DISTRIBUTION : ETL et Data Warehouse

TP du module Système d'Information Décisionnel (SID), Master 2 DATA-IA, Université Polytechnique de Bingerville.

IVOIRE DISTRIBUTION possède plusieurs magasins en Côte d'Ivoire, et ses données sont éparpillées dans sept fichiers CSV assez sales. Dans ce projet, nous construisons la chaîne complète : extraction des fichiers, audit de qualité, nettoyage documenté, puis chargement dans un entrepôt PostgreSQL en étoile pour pouvoir analyser l'activité commerciale.

## Outils

- PostgreSQL 16 sous Docker
- Python 3.11 (pandas, SQLAlchemy)
- Git et GitHub pour suivre l'avancement étape par étape

## Avancement

- [x] Étape 0 : environnement
- [x] Étape 1 : extraction
- [x] Étape 2 : audit
- [x] Étape 3 : règles de nettoyage
- [x] Étape 4 : staging
- [x] Étape 5 : data warehouse
- [x] Étape 6 : réexécutabilité et contrôles
- [x] Étape 7 : requêtes d'analyse
- [x] Étape 8 : approfondissement

## Architecture

Les données passent par trois schémas de la même base :

| Schéma | Contenu |
|---|---|
| `old_data` | copie brute des 7 fichiers CSV, tout en texte |
| `new_data` | données nettoyées avec les bons types, table `rejets` et journal `etl_log` |
| `sid_data` | entrepôt en étoile : 4 dimensions et 2 tables de faits |

## Installation

Il faut avoir Docker Desktop, Python 3.11 et Git sur la machine. Les commandes sont données pour Windows et se lancent depuis la racine du projet.

1. Cloner le dépôt puis se placer dans le dossier :
   ```
   git clone https://github.com/miezansam/ivoire-distribution-sid.git
   cd ivoire-distribution-sid
   ```
2. Copier `.env.example` en `.env` et y mettre ses propres identifiants. Le port est libre : chez nous, 5432 était déjà pris par un PostgreSQL installé sur Windows, nous avons donc utilisé 5434.
3. Lancer la base :
   ```
   docker compose up -d
   docker compose ps
   ```
   Le conteneur doit apparaître en « healthy ».
4. Créer l'environnement Python et installer les bibliothèques :
   ```
   py -3.11 -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```
5. Vérifier la connexion :
   ```
   python etl/config.py
   ```
   Si tout va bien, la version de PostgreSQL s'affiche.
6. Créer les schémas et les tables :
   ```
   type sql\01_schemas.sql | docker exec -i postgres-ivoire-distribution psql -U <utilisateur> -d <base>
   type sql\02_new_data.sql | docker exec -i postgres-ivoire-distribution psql -U <utilisateur> -d <base>
   type sql\03_sid_data.sql | docker exec -i postgres-ivoire-distribution psql -U <utilisateur> -d <base>
   ```
   (remplacer `<utilisateur>` et `<base>` par les valeurs de son `.env`, sans les chevrons)

## Exécution

Une seule commande lance toute la chaîne :
```
python etl/main.py
```
Elle enchaîne l'extraction, le staging, l'entrepôt et les contrôles. Si une étape échoue, les suivantes ne sont pas lancées. On peut la relancer sans risque : `old_data` et `new_data` sont rechargés entièrement, et l'entrepôt ne reçoit que les nouvelles lignes. Deux lancements de suite donnent exactement les mêmes chiffres.

Pour reconstruire l'entrepôt depuis zéro (l'historique des produits est alors perdu) :
```
python etl/main.py --complet
```

Chaque étape laisse une trace dans `new_data.etl_log` (début, fin, lignes lues, chargées, rejetées, statut, message d'erreur). Cette table n'est jamais vidée.

Les scripts peuvent aussi se lancer un par un, dans l'ordre ci-dessous. Les deux audits ne font pas partie de `main.py`, ils se lancent à part.

### 1. Extraction

```
python etl/extraction.py
```
Charge les 7 fichiers dans `old_data`, sans rien modifier, et affiche le nombre de lignes par table.

### 2. Audit des données brutes

```
python etl/audit.py
```
Le rapport est écrit dans `output/audit_avant.md` : valeurs vides, doublons, formats de dates, valeurs impossibles et lignes orphelines, table par table. Le détail de l'analyse, faite d'abord à la main, se trouve dans `notebooks/02_audit.ipynb`.

### 3. Nettoyage et staging

```
python etl/load_staging.py
```
Applique les règles de `docs/regles_nettoyage.md`, puis charge les données propres dans `new_data`. Notre principe : corriger quand on est sûr de la valeur, rejeter quand il faudrait deviner. Les lignes rejetées ne sont pas perdues, elles vont dans `new_data.rejets` avec le motif et la ligne d'origine.

| Table | Lignes lues | Doublons exacts | Gardées | Rejetées |
|---|---|---|---|---|
| fournisseurs | 41 | 1 | 40 | 0 |
| clients | 512 | 10 | 500 | 2 |
| produits | 125 | 5 | 120 | 0 |
| magasins | 9 | 1 | 8 | 0 |
| ventes | 1815 | 15 | 1764 | 36 |
| lignes_ventes | 5413 | 25 | 3934 | 1454 |
| stocks | 810 | 10 | 405 | 395 |

Environ 27 % des lignes de vente sont rejetées, surtout à cause de quantités nulles ou négatives. Dans une vraie entreprise, il faudrait demander au métier si les quantités négatives sont des retours de marchandise.

### 4. Audit après nettoyage

```
cd etl
python -c "from audit import auditer; auditer('new_data', '../output/audit_apres.md')"
cd ..
```
Il reste 562 ventes liées à des clients absents du fichier clients (CLI00501 à CLI00510). Nous les avons gardées volontairement pour ne pas fausser le chiffre d'affaires.

### 5. Data warehouse

```
python etl/load_dwh.py
```
Remplit le schéma en étoile `sid_data` : deux tables de faits (`fait_ventes`, `fait_stocks`) et quatre dimensions (date, client, magasin, produit). Le chargement est incrémental : seules les nouvelles lignes sont ajoutées, et un changement de prix crée une nouvelle version du produit (SCD2). Tout se fait dans une seule transaction : si une étape échoue, rien n'est enregistré.

Résultat : 3934 lignes de vente et 405 relevés de stock. Le montant total est le même qu'en staging, à 9 centimes près (arrondis). Le diagramme et les choix de modélisation sont dans `docs/schema_etoile.md`.

### 6. Contrôles

```
python etl/controles.py
```
Compare le staging et l'entrepôt : nombre de lignes de vente, nombre de relevés de stock, montant total et chiffre d'affaires. Les nombres de lignes doivent être identiques. Pour les montants, nous acceptons 1 F d'écart à cause des arrondis.

Le chiffre d'affaires ne compte que les ventes `VALIDEE`. Il est de 306 234 366 F, avec 6 centimes d'écart entre les deux schémas.

### 7. Requêtes d'analyse

```
type sql\04_requetes_analyse.sql | docker exec -i postgres-ivoire-distribution psql -U <utilisateur> -d <base>
```
Le fichier contient dix requêtes commentées. Toutes les ventes comptées sont au statut `VALIDEE`.

### 8. Approfondissement

Le chargement incrémental, l'historique des produits, la traçabilité des rejets, la réconciliation du CA et la planification sont expliqués dans `docs/approfondissement.md`. Le fichier `lancer_etl.bat` sert à lancer la chaîne depuis le Planificateur de tâches de Windows.

## Résultats

| Question | Réponse |
|---|---|
| CA global | 306 234 366 F pour 997 ventes |
| Meilleur magasin sur toute la période | MAG02, 44,9 millions de F |
| Première catégorie | Cosmétiques, 24,4 % du CA |
| Produit le plus vendu en quantité | Eau Classic 26 (PRD0026), 152 unités |
| Meilleur panier moyen | MAG05, 334 492 F |
| Produits sous le stock minimum | 138 couples magasin / produit |
| Évolution de janvier à novembre, 2025 par rapport à 2024 | -1,7 % |

## Limites

- Seul un tiers du CA environ est rattaché à un client connu. Le reste vient de ventes sans client ou de codes absents du fichier clients. Le classement des meilleurs clients est donc partiel.
- Les ventes annulées ou en cours représentent 38 % du montant total, ce qui est très élevé et serait à vérifier avec l'entreprise.
- Les ventes de 2025 s'arrêtent fin novembre, on ne peut pas comparer directement les deux années complètes.
- Presque toutes les alertes de stock concernent une quantité de 20. Elle vient sans doute de la valeur « vingt », très fréquente dans le fichier source.
- Certains noms de magasins ne correspondent pas à leur ville (Cocody à Bouaké par exemple). Nous les avons gardés tels quels et nous utilisons le code du magasin.

## Organisation du dépôt

- `data/raw/` : fichiers CSV sources, jamais modifiés
- `etl/` : scripts Python
  - `config.py` : connexion à la base
  - `extraction.py` : CSV vers `old_data`
  - `audit.py` : rapport de qualité, avant et après nettoyage
  - `regles.py` et `transform.py` : fonctions de nettoyage
  - `load_staging.py` : chargement de `new_data`
  - `load_dwh.py` : chargement de `sid_data`
  - `controles.py` : comparaison entre `new_data` et `sid_data`
  - `main.py` : lance toute la chaîne et remplit le journal
- `sql/` : création des schémas et des tables, requêtes d'analyse
- `docs/` : règles de nettoyage, schéma en étoile et questions d'approfondissement
- `notebooks/` : explorations faites à la main avant d'écrire les scripts
- `output/` : rapports d'audit générés
- `lancer_etl.bat` : lancement planifié sous Windows
