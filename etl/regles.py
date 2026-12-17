import re
import pandas as pd
import unicodedata

NOMBRES_LETTRES = {"zero": 0, "un": 1, "deux": 2, "trois": 3, "quatre": 4,
                   "cinq": 5, "six": 6, "sept": 7, "huit": 8, "neuf": 9,
                   "dix": 10, "vingt": 20}

def nettoyer_texte(v):
    """strip + espaces multiples ; vide -> None"""
    if v is None:
        return None
    v = re.sub(r"\s+", " ", str(v)).strip()
    return v or None

def en_nombre(v):
    """'3,5' -> 3.5, 'deux' -> 2, '1 200 FCFA' -> 1200 ; sinon None"""
    v = nettoyer_texte(v)
    if v is None:
        return None
    v = v.lower()
    if v in NOMBRES_LETTRES:
        return float(NOMBRES_LETTRES[v])
    v = re.sub(r"[^\d,.\-]", "", v).replace(",", ".")
    try:
        return float(v)
    except ValueError:
        return None

def en_date(v):
    """plusieurs formats -> date ISO ; impossible -> None"""
    v = nettoyer_texte(v)
    if v is None:
        return None
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d"):
        try:
            return pd.to_datetime(v, format=fmt).date()
        except ValueError:
            pass
    return None

def normaliser_texte(v):
    """normaliser le texte pour comparaison"""
    v = nettoyer_texte(v)
    if v is None:
        return None
    return v.lower() 

def corriger_email(v):
    """espace ou (at) à la place du @ ; invalide -> None"""
    v = nettoyer_texte(v)
    if v is None:
        return None
    v = v.lower()
    if "@" not in v:
        v = v.replace("(at)", "@").replace(" ", "@", 1)
    if re.fullmatch(r"[^@\s]+@[^@\s]+\.[a-z]{2,}", v):
        return v
    return None

SEXES = {"m": "M", "homme": "M", "f": "F", "femme": "F"}

def normaliser_sexe(v):
    """M/m/Homme -> M ; F/Femme -> F ; autre (X) -> None"""
    v = nettoyer_texte(v)
    if v is None:
        return None
    return SEXES.get(v.lower())

def sans_accents(v):
    return "".join(c for c in unicodedata.normalize("NFD", v) if unicodedata.category(c) != "Mn")

def normaliser_paiement(v):
    """14 écritures -> 4 modes ; inconnu -> None"""
    v = nettoyer_texte(v)
    if v is None:
        return None
    v = sans_accents(v.lower())
    if "mobile" in v or "momo" in v:
        return "Mobile Money"
    if "carte" in v or v == "cb":
        return "Carte bancaire"
    if "cheque" in v:
        return "Chèque"
    if "espece" in v or "cash" in v:
        return "Espèces"
    return None

def normaliser_statut(v):
    """Validée / VALIDEE -> VALIDEE"""
    v = nettoyer_texte(v)
    return sans_accents(v).upper() if v else None

def en_remise(v):
    """'10%' -> 0.1, '0,1' -> 0.1, '0.0' -> 0.0 ; hors [0;1] ou illisible -> None"""
    v = nettoyer_texte(v)
    if v is None:
        return 0.0                      # pas de remise renseignée = pas de remise
    n = en_nombre(v)
    if n is None:
        return None
    if "%" in v:
        n = n / 100
    return n if 0 <= n <= 1 else None

if __name__ == "__main__":
    print(en_nombre("3,5"), en_nombre("deux"), en_nombre("1 200 FCFA"), en_nombre("abc"))
    print(corriger_email(" jean.kouassi gmail.com"), corriger_email("contact(at)fournisseur.ci"), corriger_email("nimporte quoi"))
    print(nettoyer_texte("  Abidjan  "), nettoyer_texte("   "))
    print(en_date("2024-03-15"), en_date("15/03/2024"), en_date("32/13/2024"))
    print(normaliser_sexe("Homme"), normaliser_sexe("X"))