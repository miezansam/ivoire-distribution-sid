# IVOIRE DISTRIBUTION : ETL et Data Warehouse

TP du module Système d'Information Décisionnel, Master 2 DATA-IA, Université Polytechnique de Bingerville.

IVOIRE DISTRIBUTION possède plusieurs magasins en Côte d'Ivoire, et ses données sont éparpillées dans sept fichiers CSV assez sales. Dans ce projet, nous construisons la chaîne complète : extraction des fichiers, audit de qualité, nettoyage documenté, puis chargement dans un entrepôt PostgreSQL en étoile pour pouvoir analyser l'activité commerciale.

## Outils

- PostgreSQL 16 sous Docker
- Python 3.11 (pandas, SQLAlchemy)
- Git et GitHub pour suivre l'avancement étape par étape

## Avancement

- [x] Étape 0 : environnement
- [ ] Étape 1 : extraction
- [ ] Étape 2 : audit
- [ ] Étape 3 : règles de nettoyage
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