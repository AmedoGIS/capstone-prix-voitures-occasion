"""
Preparation des donnees : nettoyage, dedup, feature engineering, enrichment geographique.
Idempotent : relancable, ecrase le fichier de sortie structure.
Entrees : data/raw/lot_*.csv
Sortie  : data/processed/voitures_propres.csv

V2 (conforme au chapitre 4 du cours) :
- seuils metier et annee de reference lus depuis config.yaml (plus de constantes en dur) ;
- marque validee contre la liste des constructeurs connus (definition unique),
  variantes normalisees (Mercedes/Mercedes-Benz, Bmw/BMW, marques composees) ;
- mapping ville -> region complete pour les villes frequentes non mappees en V1 ;
- kilometrage aberrant (> seuil config) mis a NaN (ligne conservee, imputation par le pipeline) ;
- nouvelle feature modele_norm (premier token du modele, testee en V1 : gain CV documente) ;
- suppression de prix_10k et des colonnes *_code (redondantes / issues de la cible).
Lancement depuis la racine du projet : python scripts/preprocessing/prepare_data.py
"""

import os
import glob
import json
import re
import logging
import sys
import unicodedata

import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from common import load_config  # noqa: E402

CFG = load_config()
_rules = CFG["business_rules"]
RAW_DIR = CFG["data"]["raw_dir"]
PROCESSED_DIR = os.path.dirname(CFG["data"]["processed_file"])
OUT_FILE = CFG["data"]["processed_file"]
REPORT_FILE = os.path.join("reports", "preparation_rapport.json")

# Année de référence FIGÉE (config) : reproductibilité quel que soit le millésime d'exécution.
REFERENCE_YEAR = CFG["data"]["reference_year"]
PRIX_MIN, PRIX_MAX = _rules["prix_mad_min"], _rules["prix_mad_max"]
ANNEE_MIN, ANNEE_MAX = _rules["annee_min"], _rules["annee_max"]
KM_MAX_PLAUSIBLE = _rules["kilometrage_max_plausible"]
KM_PAR_AN_MAX = _rules.get("km_par_an_max", 100000)

# Données personnelles (loi 09-08) : les numéros de téléphone saisis dans le titre
# de l'annonce par certains vendeurs sont masqués avant toute publication du jeu.
PHONE_RE = re.compile(r"(?:\+212|0)[\s.\-]?[5-7](?:[\s.\-]?\d){8}")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[logging.StreamHandler()]
)
log = logging.getLogger("prepare_data")

# ============================ Ville -> Region du Maroc ============================
# 12 regions du Maroc (découpage officiel 2015)
VILLE_REGION = {
    # Casablanca-Settat
    "casablanca": "Casablanca-Settat", "mohammadia": "Casablanca-Settat",
    "berrechid": "Casablanca-Settat", "nouaceur": "Casablanca-Settat",
    "bouskoura": "Casablanca-Settat", "settat": "Casablanca-Settat",
    "el_jadida": "Casablanca-Settat", "sidi_bennour": "Casablanca-Settat",
    # Rabat-Salé-Kénitra
    "rabat": "Rabat-Salé-Kénitra", "salé": "Rabat-Salé-Kénitra", "sale": "Rabat-Salé-Kénitra",
    "kenitra": "Rabat-Salé-Kénitra", "temara": "Rabat-Salé-Kénitra",
    "skhirate": "Rabat-Salé-Kénitra", "kteira": "Rabat-Salé-Kénitra",
    # Tanger-Tétouan-Al Hoceïma
    "tanger": "Tanger-Tétouan-Al Hoceïma", "tetouan": "Tanger-Tétouan-Al Hoceïma",
    "tétouan": "Tanger-Tétouan-Al Hoceïma", "al_hoceima": "Tanger-Tétouan-Al Hoceïma",
    "alhocem": "Tanger-Tétouan-Al Hoceïma", "martil": "Tanger-Tétouan-Al Hoceïma",
    "fnideq": "Tanger-Tétouan-Al Hoceïma",
    # Fès-Meknès
    "fès": "Fès-Meknès", "fes": "Fès-Meknès", "meknes": "Fès-Meknès",
    "meknès": "Fès-Meknès", "sefrou": "Fès-Meknès", "ifrane": "Fès-Meknès",
    # Marrakech-Safi
    "marrakech": "Marrakech-Safi", "safi": "Marrakech-Safi",
    "essaouira": "Marrakech-Safi", "kelâa": "Marrakech-Safi",
    # Souss-Massa
    "agadir": "Souss-Massa", "izni": "Souss-Massa", "tiznit": "Souss-Massa",
    "taroudant": "Souss-Massa",
    # Drâa-Tafilalet
    "erkfoud": "Drâa-Tafilalet", "erzfoud": "Drâa-Tafilalet",
    "midelt": "Drâa-Tafilalet", "ouarzazate": "Drâa-Tafilalet",
    # Béni Mellal-Khénifra
    "beni_mellal": "Béni Mellal-Khénifra", "khenifra": "Béni Mellal-Khénifra",
    "khénifra": "Béni Mellal-Khénifra", "fquih_ben_saleh": "Béni Mellal-Khénifra",
    # Oriental
    "oujda": "Oriental", "nador": "Oriental", "driouch": "Oriental",
    "taourirt": "Oriental", "jerada": "Oriental",
    # Guelmim-Oued Noun
    "guelmim": "Guelmim-Oued Noun", "tan-tan": "Guelmim-Oued Noun",
    "assazag": "Guelmim-Oued Noun",
    # Laâyoune-Sakia El Hamra
    "laayoune": "Laâyoune-Sakia El Hamra", "el_aaiun": "Laâyoune-Sakia El Hamra",
    # Dakhla-Oued Ed-Dahab
    "dakhla": "Dakhla-Oued Ed-Dahab",
    # divers / périphérie Casablanca
    "anfa": "Casablanca-Settat", "ain_sebaa": "Casablanca-Settat",
    "sidi_bernoussi": "Casablanca-Settat", "hay_hassani": "Casablanca-Settat",
    "sidi_maarouf": "Casablanca-Settat", "belvédère": "Casablanca-Settat",
    "belvedere": "Casablanca-Settat", "aïn_chock": "Casablanca-Settat",
    "ain_chock": "Casablanca-Settat", "victoria": "Casablanca-Settat",
    "narjis": "Casablanca-Settat", "boustane": "Casablanca-Settat",
    "al_filline": "Rabat-Salé-Kénitra", "hay_el_fath": "Rabat-Salé-Kénitra",
    "sidi_slimane": "Rabat-Salé-Kénitra",
    "tassila": "Marrakech-Safi",
    "ahlaf": "Casablanca-Settat", "autre_secteur": "Casablanca-Settat",
    # --- V2 : villes fréquentes non mappées en V1 (comptées sur le jeu V1, clés normalisées) ---
    # Casablanca-Settat
    "mohammedia": "Casablanca-Settat", "bouznika": "Casablanca-Settat",
    "benslimane": "Casablanca-Settat", "dar_bouazza": "Casablanca-Settat",
    "had_soualem": "Casablanca-Settat", "deroua": "Casablanca-Settat",
    "tit_mellil": "Casablanca-Settat", "mediouna": "Casablanca-Settat",
    "ain_harrouda": "Casablanca-Settat", "bir_jdid": "Casablanca-Settat",
    "ben_ahmed": "Casablanca-Settat", "zemamra": "Casablanca-Settat",
    "el_gara": "Casablanca-Settat", "oualidia": "Casablanca-Settat",
    "oulad_frej": "Casablanca-Settat", "el_mansouria": "Casablanca-Settat",
    "sidi_rahal": "Casablanca-Settat", "lahraouyine": "Casablanca-Settat",
    "oulad_fares": "Casablanca-Settat", "azemmour": "Casablanca-Settat",
    # Rabat-Salé-Kénitra
    "khemisset": "Rabat-Salé-Kénitra", "sidi_kacem": "Rabat-Salé-Kénitra",
    "tifelt": "Rabat-Salé-Kénitra", "skhirat": "Rabat-Salé-Kénitra",
    "tamesna": "Rabat-Salé-Kénitra", "ain_aouda": "Rabat-Salé-Kénitra",
    "souk_el_arbaa": "Rabat-Salé-Kénitra", "sidi_allal_el_bahraoui": "Rabat-Salé-Kénitra",
    "mechra_bel_ksiri": "Rabat-Salé-Kénitra", "sidi_yahya_el_gharb": "Rabat-Salé-Kénitra",
    "jorf_el_melha": "Rabat-Salé-Kénitra", "ain_attig": "Rabat-Salé-Kénitra",
    "rommani": "Rabat-Salé-Kénitra", "ain_tizgha": "Rabat-Salé-Kénitra",
    # Tanger-Tétouan-Al Hoceïma
    "larache": "Tanger-Tétouan-Al Hoceïma", "ksar_el_kebir": "Tanger-Tétouan-Al Hoceïma",
    "ouazzane": "Tanger-Tétouan-Al Hoceïma", "mdiq": "Tanger-Tétouan-Al Hoceïma",
    "moulay_bousselham": "Tanger-Tétouan-Al Hoceïma", "chefchaouen": "Tanger-Tétouan-Al Hoceïma",
    "asilah": "Tanger-Tétouan-Al Hoceïma", "ksar_es_seghir": "Tanger-Tétouan-Al Hoceïma",
    "imzouren": "Tanger-Tétouan-Al Hoceïma", "targuist": "Tanger-Tétouan-Al Hoceïma",
    # Fès-Meknès
    "taza": "Fès-Meknès", "azrou": "Fès-Meknès", "taounate": "Fès-Meknès",
    "el_hajeb": "Fès-Meknès", "ain_taoujdate": "Fès-Meknès",
    "outat_el_haj": "Fès-Meknès", "imouzzer_kendar": "Fès-Meknès",
    "karia_ba_mohamed": "Fès-Meknès", "boufkrane": "Fès-Meknès",
    "ribat_el_kheir": "Fès-Meknès", "mechouar_fes_jdid": "Fès-Meknès",
    "ain_cheggag": "Fès-Meknès", "tahla": "Fès-Meknès",
    # Marrakech-Safi
    "el_kelaa_des_sraghna": "Marrakech-Safi", "ben_guerir": "Marrakech-Safi",
    "youssoufia": "Marrakech-Safi", "chichaoua": "Marrakech-Safi",
    "laattaouia": "Marrakech-Safi", "echemmaia": "Marrakech-Safi",
    "tamensourt": "Marrakech-Safi", "ait_ourir": "Marrakech-Safi",
    "imintanoute": "Marrakech-Safi", "sebt_gzoula": "Marrakech-Safi",
    "sid_l'mokhtar": "Marrakech-Safi",
    # Souss-Massa
    "ait_melloul": "Souss-Massa", "ouled_teima": "Souss-Massa",
    "inzegan": "Souss-Massa", "agadir_melloul": "Souss-Massa",
    "biougra": "Souss-Massa", "tata": "Souss-Massa",
    "ouled_berhil": "Souss-Massa", "belfaa": "Souss-Massa",
    "sidi_bibi": "Souss-Massa", "dcheira": "Souss-Massa",
    # Béni Mellal-Khénifra
    "khouribga": "Béni Mellal-Khénifra", "oued_zem": "Béni Mellal-Khénifra",
    "kasba_tadla": "Béni Mellal-Khénifra", "souk_sebt_ouled_nemma": "Béni Mellal-Khénifra",
    "azilal": "Béni Mellal-Khénifra", "mrir't": "Béni Mellal-Khénifra",
    "bejaad": "Béni Mellal-Khénifra", "demnate": "Béni Mellal-Khénifra",
    "el_ksiba": "Béni Mellal-Khénifra", "aguelmous": "Béni Mellal-Khénifra",
    # Oriental
    "berkane": "Oriental", "guercif": "Oriental", "zaio": "Oriental",
    "saidia": "Oriental", "al_oioun_sidi_mellouk": "Oriental",
    "bouarfa": "Oriental", "ahfir": "Oriental", "al_aaroui": "Oriental",
    # Drâa-Tafilalet
    "errachidia": "Drâa-Tafilalet", "tinghir": "Drâa-Tafilalet",
    "zagora": "Drâa-Tafilalet", "missour": "Drâa-Tafilalet",
    "arfoud": "Drâa-Tafilalet", "er_rich": "Drâa-Tafilalet",
    "kalaat_m'gouna": "Drâa-Tafilalet", "boumalne_dades": "Drâa-Tafilalet",
    "boudnib": "Drâa-Tafilalet",
    # Guelmim-Oued Noun / Laâyoune-Sakia El Hamra
    # Correction audit 17/12/2026 : Es-Semara relève de Laâyoune-Sakia El Hamra (découpage 2015),
    # pas de Guelmim-Oued Noun (divergence avec le référentiel villes_maroc.csv).
    "tan_tan": "Guelmim-Oued Noun", "sidi_ifni": "Guelmim-Oued Noun",
    "bouizakarne": "Guelmim-Oued Noun",
    "assa": "Guelmim-Oued Noun",  # V3 (audit E1) : Assa était sans région (1 ligne)
    "es_semara": "Laâyoune-Sakia El Hamra",
    "boujdour": "Laâyoune-Sakia El Hamra",
}


def normaliser_ville(v):
    if pd.isna(v):
        return None
    v = str(v).strip().lower()
    v = re.sub(r"[’'\"]", "'", v)
    v = re.sub(r"[àáâäãå]", "a", v)
    v = re.sub(r"[èéêë]", "e", v)
    v = re.sub(r"[ìíîï]", "i", v)
    v = re.sub(r"[òóôöõ]", "o", v)
    v = re.sub(r"[ùúûü]", "u", v)
    v = re.sub(r"[ç]", "c", v)
    v = re.sub(r"[ñ]", "n", v)
    v = re.sub(r"[\s\-]+", "_", v)
    v = re.sub(r"_+", "_", v).strip("_")
    return VILLE_REGION.get(v, None)


# Marques automobiles connues (référence pour valider l'extraction de la marque)
MARQUES_CONNUES = {
    "abarth", "acura", "alfa romeo", "alpine", "aston martin", "audi", "bmw",
    "bentley", "buick", "cadillac", "changan", "cherry", "chery", "chevrolet",
    "chrysler", "citroën", "citroen", "cupra", "dacia", "daewoo", "daihatsu",
    "dodge", "ds", "fiat", "ford", "gmc", "geely", "gwm", "honda", "hyundai",
    "infiniti", "isuzu", "iveco", "jaguar", "jeep", "kia", "lada", "lancia",
    "land rover", "range rover", "lexus", "ligier", "lincoln", "lucid", "mahindra", "maruti",
    "maserati", "mazda", "mclaren", "mercedes", "mercedes-benz", "mg", "mini",
    "mitsubishi", "nissan", "opel", "peugeot", "polestar", "porsche", "renault",
    "rivian", "rolls-royce", "rover", "saab", "seat", "skoda", "smart",
    "ssangyong", "subaru", "suzuki", "tesla", "toyota", "volkswagen", "volvo",
}



# Formes normalisées canoniques des marques (regroupement des variantes V1 :
# "Mercedes" / "Mercedes-Benz" / "MERCEDES-BENZ", "Bmw" / "BMW", casse, accents)
MARQUE_CANONIQUE = {
    "mercedes": "Mercedes-Benz",
    "mercedes-benz": "Mercedes-Benz",
    "bmw": "BMW",
    "citroen": "Citroën",
    "citroën": "Citroën",
    "ds": "DS",
    "gmc": "GMC",
    "mg": "MG",
    "vw": "Volkswagen",
    "range rover": "Land Rover",
}


def _fold(s: str) -> str:
    """Minuscule sans accents (comparaisons insensibles aux diacritiques)."""
    s = unicodedata.normalize("NFKD", str(s))
    return "".join(c for c in s if not unicodedata.combining(c)).lower()


def _tokens_marque(marque: str) -> tuple[str, ...]:
    return tuple(_fold(marque).replace("-", " ").split())


# Marques composées : correspondance la plus longue en tokens, puis en caractères.
_MARQUES_TOKENS: list[tuple[tuple[str, ...], str]] = []
_vus_marques: set[tuple[str, ...]] = set()
for _m in sorted(MARQUES_CONNUES, key=lambda m: (len(_tokens_marque(m)), len(m)), reverse=True):
    _mt = _tokens_marque(_m)
    if _mt in _vus_marques:
        continue
    _vus_marques.add(_mt)
    _MARQUES_TOKENS.append((_mt, MARQUE_CANONIQUE.get(_m, _m.title())))
# Alias / variantes orthographiques fréquentes dans les annonces.
_MARQUES_TOKENS += [
    (("vw",), "Volkswagen"),
    (("range", "rover"), "Land Rover"),
    (("mercedes", "benz"), "Mercedes-Benz"),
    (("volswagen",), "Volkswagen"),
    (("reneault",), "Renault"),
]
_MARQUES_TOKENS.sort(key=lambda item: (len(item[0]), len(" ".join(item[0]))), reverse=True)

# Repli : sujet commençant par un modèle non ambigu (ex. « Clio 5… », « Golf 8… »)
# -> marque déduite du modèle. Liste volontairement conservative (modèles mono-marque).
MODELE_VERS_MARQUE = {
    "clio": "Renault", "mégane": "Renault", "megane": "Renault", "megan": "Renault",
    "fluence": "Renault", "talisman": "Renault", "captur": "Renault", "kangoo": "Renault",
    "golf": "Volkswagen", "polo": "Volkswagen", "tiguan": "Volkswagen",
    "touareg": "Volkswagen", "passat": "Volkswagen", "touran": "Volkswagen",
    "caddy": "Volkswagen", "sharan": "Volkswagen", "t roc": "Volkswagen",
    "jetta": "Volkswagen", "volswagen": "Volkswagen",
    "tucson": "Hyundai", "santa": "Hyundai", "accent": "Hyundai",
    "duster": "Dacia", "sandero": "Dacia", "logan": "Dacia", "jogger": "Dacia",
    "208": "Peugeot", "308": "Peugeot", "508": "Peugeot", "2008": "Peugeot",
    "3008": "Peugeot", "5008": "Peugeot", "rifter": "Peugeot",
    "c1": "Citroën", "c3": "Citroën", "c4": "Citroën", "c5": "Citroën",
    "berlingo": "Citroën", "c4 cactus": "Citroën",
    "focus": "Ford", "fiesta": "Ford", "puma": "Ford", "kuga": "Ford",
    "qashqai": "Nissan", "juke": "Nissan",
    "corsa": "Opel", "astra": "Opel", "mokka": "Opel",
    "picanto": "Kia", "ceed": "Kia",
    "corolla": "Toyota", "yaris": "Toyota",
    "classe": "Mercedes-Benz", "c200": "Mercedes-Benz", "glc": "Mercedes-Benz",
    "arona": "Seat", "korando": "SsangYong", "giulietta": "Alfa Romeo",
    "velar": "Land Rover", "express": "Renault", "reneault": "Renault",
}

_PREFIXES_SUJET = re.compile(
    r"^(?:stellantis|belle|beau|super|vends|vds|vente|voiture)\s*(?:[-–—:]\s*)?",
    flags=re.IGNORECASE,
)


def _nettoyer_sujet_marque(sujet: str) -> str:
    """Retire emoji, identifiant de listing et préfixes éditoriaux avant extraction."""
    s = str(sujet).strip()
    s = re.sub(r"^[^\wÀ-ÿ]+", "", s)             # emoji / ponctuation initiale
    s = re.sub(r"^\d{2,6}\s*[-–—:]\s*", "", s)   # « 1821 - Nissan Juke »
    s = _PREFIXES_SUJET.sub("", s)               # « Stellantis - RENAULT Clio »
    return s.strip()


def nettoyer_marque(sujet):
    """Extrait la marque depuis le SUJET COMPLET de l'annonce (V4).

    Gère : marque en tête, sujets préfixés (ID de listing, « Stellantis - »,
    « Belle … », « 1ère main … », emoji), variantes/casse/accents, marques
    composées, puis repli documenté sur un modèle mono-marque en tête.
    Retourne None si aucune marque fiable n'est identifiable.
    """
    if pd.isna(sujet):
        return None
    s = str(sujet).strip()
    if len(s) < 2:
        return None
    low = _fold(_nettoyer_sujet_marque(s)).replace("-", " ")
    low = re.sub(r"\s+", " ", low).strip()
    if not low:
        return None
    tokens = re.findall(r"[a-z0-9]+", low)
    if not tokens:
        return None
    # 1) marque connue dans les premiers tokens (gère préfixes et tournures)
    for i in range(0, min(len(tokens), 8)):
        for mt, canon in _MARQUES_TOKENS:
            if tuple(tokens[i:i + len(mt)]) == mt:
                return canon
    # 2) repli sur un modèle mono-marque présent dans les premiers tokens (1 ou 2 tokens)
    for i in range(0, min(len(tokens), 8)):
        for n in (2, 1):
            if len(tokens) >= i + n:
                cand = " ".join(tokens[i:i + n])
                if cand in MODELE_VERS_MARQUE:
                    return MODELE_VERS_MARQUE[cand]
    return None


def modele_norm(m):
    """Premier token du modèle (ex. 'Logan', '208', 'C220d') mis en casse titre.

    Feature construite testée en V1 (CV 3 plis, train seul : MAE 63 029 -> 60 936,
    R² 0,239 -> 0,247) puis conservée en V2 — voir docs/log_features.md.
    Les modalités rares sont regroupées par le pipeline (min_frequency).
    """
    if pd.isna(m):
        return None
    tokens = str(m).strip().split()
    return tokens[0].title() if tokens else None


# ---------------------- V4 : extraction robuste du modèle ----------------------
_STOPWORDS_MODELE = {
    "a", "au", "aux", "le", "la", "les", "de", "du", "des", "en", "et", "ou", "sur", "par",
    "pour", "avec", "sans", "tres", "bon", "bonne", "beau", "belle", "prix", "occasion",
    "voiture", "voitures", "auto", "autos", "vehicule", "vehicules", "vendre", "vente", "vends",
    "vds", "stellantis", "1ere", "modele", "version", "pack", "full", "options", "option", "diesel", "essence",
    "hybride", "electrique", "manuelle", "automatique", "gpl", "lpg", "km", "ans", "an", "cv",
    "ch", "1er", "main", "expertisee", "financement", "affaire", "saisir", "urgent", "cause",
    "depart", "etranger", "premiere", "nouvelle", "neuf", "neuve", "clim", "climatisation",
    "gps", "toit", "ouvrant", "panoramique", "cuir", "camera", "radar", "sieges", "chauffants",
    "jantes", "alu", "papiers", "jours", "assurance", "bonjour", "salam", "salut", "vends",
    "vend", "belle", "bien", "tres", "super", "etat", "impeccable", "like", "new", "top",
    "gt", "gti", "amg", "line", "4matic", "sport", "coupe", "cabriolet", "luxe", "confort",
    "style", "business", "premium", "limited", "edition", "collection",
    "je", "mon", "ma", "mes", "ton", "ta", "votre", "notre", "ce", "cette", "un", "une",
    "0", "vehicules", "grand", "petit", "belle", "jolie", "propre", "marche", "bien",
}
# Familles composées : on conserve les deux tokens (Classe E, Série 5, Range Rover).
_JOIN_NEXT = {"classe", "serie", "range"}
# Noms de villes (clés de VILLE_REGION) : un titre « Dacia Casablanca » n'a pas de modèle.
_VILLES_STOP = {t for k in VILLE_REGION for t in k.split("_") if len(t) >= 4}


def _brand_words(marque):
    if not marque or pd.isna(marque):
        return set()
    words = set(re.findall(r"[a-z0-9]+", _fold(marque).replace("-", " ")))
    if marque == "Mercedes-Benz":
        words |= {"mercedes", "benz"}
    if marque == "Volkswagen":
        words |= {"vw"}
    if marque == "Citroën":
        words |= {"citroen"}
    if marque == "Land Rover":
        words |= {"land", "rover"}
    return words


def extraire_modele_norm(sujet, marque=None):
    """Extrait la famille de modèle depuis le SUJET, en tenant compte de la marque.

    V4 : gère les préfixes de listing (« 1821 - Nissan Juke », « Stellantis - RENAULT
    Clio », « 1ère main MERCEDES CLS », « Belle Citroën C3 », emoji) en repositionnant
    la recherche après le token de marque. Conserve les familles composées
    (Classe E -> Classe_E, Série 5 -> Serie_5, Range Rover -> Range_Rover).
    Retourne None si aucun token informatif (le pipeline impute « Inconnu »).
    """
    if pd.isna(sujet):
        return None
    tokens = re.findall(r"[A-Za-zÀ-ÿ0-9]+(?:-[A-Za-zÀ-ÿ0-9]+)*", str(sujet))
    if not tokens:
        return None
    mq = marque if (marque and not pd.isna(marque)) else None
    if mq is None:
        for i in range(min(3, len(tokens))):
            cand = nettoyer_marque(" ".join(tokens[i:]))
            if cand:
                mq = cand
                break
    brand = _brand_words(mq)
    if not brand:
        # Sans marque identifiable, le premier token est du bruit (ville, « à vendre », etc.) :
        # modele_norm reste manquant (imputé « Inconnu » par le pipeline).
        return None
    # Se placer après le token de marque (gère les préfixes ID/Stellantis/1ère main/emoji).
    i = 0
    # « Range Rover » est une famille de modèles Land Rover, pas un préfixe de marque :
    # on la laisse au début pour que la règle _JOIN_NEXT produise Range_Rover.
    est_range_rover = (len(tokens) >= 2 and _fold(tokens[0]) == "range"
                       and _fold(tokens[1]) == "rover")
    if not est_range_rover:
        for idx, tok in enumerate(tokens[:12]):
            tf = _fold(tok)
            est_marque = tf in brand or ("-" in tf and all(p in brand for p in tf.split("-")))
            if est_marque:
                i = idx + 1
                break
    while i < len(tokens):
        tf = _fold(tokens[i])
        # « 2008 » est un modèle Peugeot fréquent : un token 19xx/20xx n'est traité comme
        # année que s'il ne s'agit pas de 2008.
        est_annee = bool(re.fullmatch(r"(19|20)\d{2}", tf)) and tf != "2008"
        est_marque = tf in brand or ("-" in tf and all(p in brand for p in tf.split("-")))
        if est_marque or tf in _STOPWORDS_MODELE or tf in _VILLES_STOP or est_annee:
            i += 1
            continue
        break
    rest = tokens[i:]
    if not rest:
        return None
    t0 = _fold(rest[0])
    t0 = re.sub(r"-(19|20)\d{2}$", "", t0) or t0  # « C220d-2016 » -> « C220d »
    if mq is None and re.fullmatch(r"\d{1,2}", t0):
        return None
    if t0 in _JOIN_NEXT:
        if len(rest) > 1:
            t1 = _fold(rest[1])
            # Classe A / Classe E / Série 5 : le second token est conservé même si c'est une lettre
            if len(t1) == 1 or t1 not in _STOPWORDS_MODELE:
                return f"{t0.title()}_{t1.title()}"
        return None  # « Classe » seul n'identifie pas une famille
    return t0.title()


def masquer_telephones(v):
    """Remplace tout numéro de téléphone présent dans un texte par [téléphone masqué]."""
    if pd.isna(v):
        return v
    return PHONE_RE.sub("[téléphone masqué]", str(v))


def charger_donnees():
    fichiers = sorted(glob.glob(os.path.join(RAW_DIR, "lot_*.csv")))
    if not fichiers:
        raise FileNotFoundError(f"Aucun lot trouve dans {RAW_DIR}")
    dfs = [pd.read_csv(f, dtype={"city_id": str, "area_id": str}) for f in fichiers]
    df = pd.concat(dfs, ignore_index=True)
    log.info(f"{len(df)} lignes brutes chargees depuis {len(fichiers)} lots")
    return df


def preparer(df, rapport=None):
    """Nettoie et enrichit le jeu brut. `rapport` (dict, optionnel) reçoit le décompte
    de chaque étape (écrit ensuite dans reports/preparation_rapport.json)."""
    if rapport is None:
        rapport = {}
    etapes = []
    n0 = len(df)
    rapport["lignes_brutes_lots"] = int(n0)

    # Masquage des téléphones dans le titre (loi 09-08) — AVANT tout export
    n_tel = int(df["sujet"].fillna("").astype(str).str.contains(PHONE_RE).sum())
    df = df.copy()
    df["sujet"] = df["sujet"].apply(masquer_telephones)
    log.info(f"Telephones masques dans le sujet : {n_tel} lignes")
    etapes.append({"etape": "masquage_telephones", "avant": n0, "apres": n0,
                   "exclues": 0, "lignes_modifiees": n_tel})

    # Dedup par id_annonce (garder le plus récent / le premier)
    df = df.drop_duplicates(subset=["id_annonce"], keep="first")
    log.info(f"Dedup id_annonce : {n0} -> {len(df)}")
    etapes.append({"etape": "dedup_id_annonce", "avant": n0, "apres": int(len(df)),
                   "exclues": int(n0 - len(df))})

    # Cible : on ne garde que les annonces avec un prix (indispensable pour la regression)
    n_prix = len(df)
    df = df.dropna(subset=["prix_mad"])
    log.info(f"Prix requis : {n_prix} -> {len(df)} (suppr {n_prix - len(df)} sans prix)")
    etapes.append({"etape": "prix_requis", "avant": n_prix, "apres": int(len(df)),
                   "exclues": int(n_prix - len(df)), "motif": "cible manquante (non imputable)"})

    # Nettoyage types numeriques
    for col in ["prix_mad", "annee", "kilometrage", "city_id", "area_id"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # Filtrage des plages métier (chap. 4 - nettoyage : pas de suppression silencieuse, seuils config)
    n_avant = len(df)
    n_prix_bas = int((df["prix_mad"] < PRIX_MIN).sum())
    n_prix_haut = int((df["prix_mad"] > PRIX_MAX).sum())
    df = df[(df["prix_mad"] >= PRIX_MIN) & (df["prix_mad"] <= PRIX_MAX)]
    n_apres_prix = len(df)
    etapes.append({"etape": "plage_prix", "avant": n_avant, "apres": int(n_apres_prix),
                   "exclues": int(n_avant - n_apres_prix),
                   "detail": {"prix_inferieur_min": n_prix_bas, "prix_superieur_max": n_prix_haut},
                   "bornes": [PRIX_MIN, PRIX_MAX]})
    n_annee_av = len(df)
    n_annee_hors = int((df["annee"].notna() & ~df["annee"].between(ANNEE_MIN, ANNEE_MAX)).sum())
    df = df[df["annee"].isna() | df["annee"].between(ANNEE_MIN, ANNEE_MAX)]
    etapes.append({"etape": "plage_annee", "avant": n_annee_av, "apres": int(len(df)),
                   "exclues": int(n_annee_av - len(df)),
                   "detail": {"annee_hors_plage": n_annee_hors, "annee_manquante_conservee": int(df["annee"].isna().sum())},
                   "bornes": [ANNEE_MIN, ANNEE_MAX]})
    n_km_neg = int((df["kilometrage"] < 0).sum())
    n_km_av = len(df)
    df = df[df["kilometrage"].isna() | (df["kilometrage"] >= 0)]
    log.info(f"Plages metier (prix/annee/km) : {n_avant} -> {len(df)} "
             f"(suppr {n_avant - len(df)} hors perimetre, dont km<0 : {n_km_neg})")
    etapes.append({"etape": "km_negatif", "avant": n_km_av, "apres": int(len(df)),
                   "exclues": int(n_km_av - len(df))})

    # Kilométrage aberrant (> seuil de plausibilité config) -> NaN : ligne CONSERVÉE,
    # valeur imputée par le pipeline (médiane d'entraînement). Écart V1 : la ligne était gardée telle quelle.
    n_km_aberrant = int((df["kilometrage"] > KM_MAX_PLAUSIBLE).sum())
    df.loc[df["kilometrage"] > KM_MAX_PLAUSIBLE, "kilometrage"] = pd.NA
    log.info(f"Kilometrage > {KM_MAX_PLAUSIBLE} mis a NaN (imputation pipeline) : {n_km_aberrant} lignes")
    etapes.append({"etape": "km_aberrant_mis_a_nan", "avant": len(df), "apres": int(len(df)),
                   "exclues": 0, "lignes_modifiees": n_km_aberrant, "seuil": KM_MAX_PLAUSIBLE})

    # Nettoyage marque
    df["marque"] = df["sujet"].apply(nettoyer_marque)  # sujet complet (marques composées)

    # Enrichissement géographique : région
    df["ville_norm"] = df["ville"].apply(normaliser_ville)
    df["region"] = df["ville_norm"]

    # Feature engineering (mêmes formules à l'entraînement et à l'inférence — chap. 4)
    # V3 : modele_norm extrait du sujet en tenant compte de la marque (C7)
    df["modele_norm"] = [extraire_modele_norm(s, m) for s, m in zip(df["sujet"], df["marque"])]
    df["age_vehicule"] = REFERENCE_YEAR - df["annee"]
    # V3 (C4) : âge <= 0 -> km/an non défini (NaN, imputé par le pipeline) au lieu de diviser par 1 ;
    # km/an > seuil de plausibilité (config) -> NaN.
    age_pos = df["age_vehicule"].where(df["age_vehicule"] > 0)
    km_par_an = df["kilometrage"] / age_pos
    n_age_non_pos = int((df["annee"].notna() & (df["age_vehicule"] <= 0)).sum())
    n_km_an_aberrant = int((km_par_an > KM_PAR_AN_MAX).sum())
    df["km_par_an"] = km_par_an.where(km_par_an <= KM_PAR_AN_MAX)
    etapes.append({"etape": "km_par_an_invalide_mis_a_nan", "avant": len(df), "apres": int(len(df)),
                   "exclues": 0, "lignes_modifiees": n_age_non_pos + n_km_an_aberrant,
                   "detail": {"age_non_positif": n_age_non_pos, "km_par_an_superieur_seuil": n_km_an_aberrant},
                   "seuil": KM_PAR_AN_MAX})
    # NOTE V2 : prix_10k (copie rescalée de la cible) et colonnes *_code supprimés —
    # l'encodage est fait dans le pipeline sklearn, la cible n'est jamais une feature.

    # Colonnes retenues pour la modelisation
    colonnes = [
        "id_annonce", "sujet", "marque", "modele", "modele_norm", "prix_mad",
        "annee", "kilometrage", "age_vehicule", "km_par_an",
        "boite_vitesses", "energie", "ville", "region", "city_id", "area_id",
        "date_collecte", "lien"
    ]
    colonnes = [c for c in colonnes if c in df.columns]
    df = df[colonnes]

    log.info(f"Données préparées : {len(df)} lignes, {len(df.columns)} colonnes")
    rapport["etapes"] = etapes
    rapport["lignes_finales"] = int(len(df))
    rapport["colonnes_finales"] = int(len(df.columns))
    rapport["qualite_finale"] = {
        "marque_manquante": int(df["marque"].isna().sum()),
        "region_manquante": int(df["region"].isna().sum()),
        "modele_norm_manquant": int(df["modele_norm"].isna().sum()),
        "modele_norm_modalites": int(df["modele_norm"].nunique()),
        "telephones_restants": int(df["sujet"].fillna("").astype(str).str.contains(PHONE_RE).sum()),
    }
    return df


def main():
    os.makedirs(PROCESSED_DIR, exist_ok=True)
    os.makedirs(os.path.dirname(REPORT_FILE), exist_ok=True)
    df = charger_donnees()
    rapport = {}
    df = preparer(df, rapport)
    df.to_csv(OUT_FILE, index=False, encoding="utf-8")
    rapport["fichier_sortie"] = OUT_FILE
    rapport["reference_year"] = REFERENCE_YEAR
    with open(REPORT_FILE, "w", encoding="utf-8") as f:
        json.dump(rapport, f, ensure_ascii=False, indent=2)
    log.info(f"Sauvegarde : {OUT_FILE} ({len(df)} lignes)")
    log.info(f"Rapport de préparation : {REPORT_FILE}")
    print("\n--- Aperçu ---")
    print(df.head().to_string())
    print("\n--- Répartition par région ---")
    print(df["region"].value_counts(dropna=False).to_string())
    print("\n--- Cible prix (MAD) ---")
    print(df["prix_mad"].describe().to_string())


if __name__ == "__main__":
    main()
