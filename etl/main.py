import sys
from datetime import datetime
from sqlalchemy import text
from config import engine
import extraction
import load_staging
import load_dwh
import controles

TABLES = ["clients", "produits", "magasins", "fournisseurs", "ventes", "lignes_ventes", "stocks"]


def compter(schema, tables):
    with engine.connect() as con:
        return sum(con.execute(text(f"SELECT COUNT(*) FROM {schema}.{t}")).scalar() for t in tables)


# chaque fonction renvoie (lignes lues, chargées, rejetées)
# resultat = ce que l'étape a renvoyé (seul load_dwh renvoie son nombre de lignes ajoutées)
def bilan_extraction(resultat):
    n = compter("old_data", TABLES)
    return n, n, 0


def bilan_staging(resultat):
    return compter("old_data", TABLES), compter("new_data", TABLES), compter("new_data", ["rejets"])


def bilan_entrepot(resultat):
    lues = compter("new_data", ["lignes_ventes", "stocks"])
    return lues, resultat, 0


def bilan_controles(resultat):
    return None, None, None


ETAPES = [
    ("extraction", extraction.main, bilan_extraction),
    ("staging", load_staging.main, bilan_staging),
    ("entrepot", load_dwh.main, bilan_entrepot),
    ("controles", controles.main, bilan_controles),
]


def journaliser(execution, etape, debut, bilan, statut, message=None):
    lues, chargees, rejetees = bilan
    # transaction à part : la trace reste même si l'étape a échoué
    with engine.begin() as con:
        con.execute(text("""
            INSERT INTO new_data.etl_log
                (execution, etape, debut, fin, lignes_lues, lignes_chargees,
                 lignes_rejetees, statut, message)
            VALUES (:execution, :etape, :debut, :fin, :lues, :chargees,
                    :rejetees, :statut, :message)"""),
            {"execution": execution, "etape": etape, "debut": debut, "fin": datetime.now(),
             "lues": lues, "chargees": chargees, "rejetees": rejetees,
             "statut": statut, "message": message})


def main():
    execution = datetime.now()   # même valeur pour toutes les étapes d'un lancement

    for nom, lancer, faire_bilan in ETAPES:
        print(f"\n--- {nom} ---")
        debut = datetime.now()
        try:
            resultat = lancer()
            bilan = faire_bilan(resultat)
        except Exception as e:
            journaliser(execution, nom, debut, (None, None, None), "ERREUR", str(e)[:500])
            print(f"Échec de l'étape {nom} : {str(e)[:500]}")
            sys.exit(1)   # on n'exécute pas les étapes suivantes
        journaliser(execution, nom, debut, bilan, "OK")

    print("\nChaîne terminée sans erreur")


if __name__ == "__main__":
    main()
