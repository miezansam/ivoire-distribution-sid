import os
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

# Chemins
RACINE = Path(__file__).resolve().parent.parent
DOSSIER_RAW = RACINE / "data" / "raw"
DOSSIER_OUTPUT = RACINE / "output"

# Paramètres de connexion lus dans .env
load_dotenv(RACINE / ".env")
UTILISATEUR = os.getenv("POSTGRES_USER")
MOT_DE_PASSE = os.getenv("POSTGRES_PASSWORD")
BASE = os.getenv("POSTGRES_DB")
PORT = os.getenv("POSTGRES_PORT")
HOTE = os.getenv("POSTGRES_HOST")

URL = f"postgresql+psycopg2://{UTILISATEUR}:{MOT_DE_PASSE}@{HOTE}:{PORT}/{BASE}"
engine = create_engine(URL)

if __name__ == "__main__":
    with engine.connect() as connexion:
        resultat = connexion.execute(text("SELECT version()"))
        print(resultat.scalar())