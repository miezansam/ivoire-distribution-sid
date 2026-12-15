import pandas as pd
from config import engine, DOSSIER_RAW

date_chargement = pd.Timestamp.now()                       

for fichier in DOSSIER_RAW.glob("*.csv"):  
    nom_table = fichier.stem               

    df = pd.read_csv(fichier, sep="," , encoding="utf-8-sig", dtype="str", keep_default_na=False)                
    df["date_chargement"] = date_chargement

    df.to_sql(nom_table, engine, if_exists="replace", index=False, schema="old_data")                   

    print(f"{nom_table} : {len(df)} lignes")