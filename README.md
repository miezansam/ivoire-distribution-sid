# IVOIRE DISTRIBUTION : ETL et Data Warehouse

TP du module Système d'Information Décisionnel, Master 2 DATA-IA, Université Polytechnique de Bingerville.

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
- [ ] Étape 4 : staging
- [ ] Étape 5 : data warehouse
- [ ] Étape 6 : réexécutabilité et contrôles
- [ ] Étape 7 : requêtes d'analyse
- [ ] Étape 8 : approfondissement

## Installation

Il faut avoir Docker Desktop, Python 3.11 et Git sur la machine.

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

6. Créer les schémas de la base :
   ```
   docker exec -i postgres-ivoire-distribution psql -U <utilisateur> -d <base> < sql/01_schemas.sql
   ```
   (remplacer `<utilisateur>` et `<base>` par les valeurs de son `.env`)
7. Charger les fichiers bruts dans `old_data` :
   ```
   python etl/extraction.py
   ```
   Le script affiche le nombre de lignes chargées pour chacune des 7 tables. On peut le relancer sans risque : les tables sont remplacées à chaque fois, sans doublons.

8. Lancer l'audit de qualité sur les données brutes :
   ```
   python etl/audit.py
   ```
   Le rapport est écrit dans `output/audit_avant.md` : valeurs vides, doublons, formats de dates, valeurs impossibles et lignes orphelines, table par table. Le détail de l'analyse, faite d'abord à la main, se trouve dans `notebooks/02_audit.ipynb`.


## Organisation du dépôt

- `etl/` : scripts Python (connexion, extraction, audit)
- `sql/` : scripts de création des schémas
- `notebooks/` : explorations faites à la main avant d'écrire les scripts
- `output/` : rapports générés (audit)