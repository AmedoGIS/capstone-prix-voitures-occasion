"""Tests unitaires des fonctions de préparation V2 (chapitre 4 du cours)."""

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

spec = importlib.util.spec_from_file_location(
    "prepare_data", ROOT / "scripts" / "preprocessing" / "prepare_data.py")
prep = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prep)


def test_marque_simple_et_casse():
    assert prep.nettoyer_marque("Dacia Sandero 2020") == "Dacia"
    assert prep.nettoyer_marque("HYUNDAI SANTA FE") == "Hyundai"
    assert prep.nettoyer_marque("FIAT 500X") == "Fiat"


def test_marque_variantes_normalisees():
    assert prep.nettoyer_marque("Mercedes C220d") == "Mercedes-Benz"
    assert prep.nettoyer_marque("MERCEDES-BENZ Classe C") == "Mercedes-Benz"
    assert prep.nettoyer_marque("Bmw X3") == "BMW"
    assert prep.nettoyer_marque("VW Golf 8") == "Volkswagen"


def test_marque_composees():
    assert prep.nettoyer_marque("Land Rover Defender") == "Land Rover"
    assert prep.nettoyer_marque("LAND-ROVER Evoque") == "Land Rover"
    assert prep.nettoyer_marque("Range Rover Vogue") == "Land Rover"
    assert prep.nettoyer_marque("Alfa Romeo Stelvio") == "Alfa Romeo"


def test_marque_repli_modele():
    assert prep.nettoyer_marque("Clio 5 essence") == "Renault"
    assert prep.nettoyer_marque("Golf 8 GTI") == "Volkswagen"
    assert prep.nettoyer_marque("Tucson 2021") == "Hyundai"


def test_marque_aberrantes_rejetees():
    assert prep.nettoyer_marque("Bonjour, belle voiture") is None
    assert prep.nettoyer_marque("Modele 2020 premiere main") is None
    assert prep.nettoyer_marque("Casablanca centre ville") is None
    assert prep.nettoyer_marque(None) is None


def test_marque_sujets_prefixes_v4():
    # V4 : identifiants de listing, « Stellantis - », tournures et emoji.
    assert prep.nettoyer_marque("1821 - Nissan Juke 2021 expertisée") == "Nissan"
    assert prep.nettoyer_marque("Stellantis - RENAULT Clio - 2025") == "Renault"
    assert prep.nettoyer_marque("1ère main MERCEDES CLS 400d") == "Mercedes-Benz"
    assert prep.nettoyer_marque("Belle Citroën C3") == "Citroën"
    assert prep.nettoyer_marque("🚘 KIA SORENTO EXECUTIVE") == "Kia"
    assert prep.nettoyer_marque("Vente Audi Q5 modèle 2023") == "Audi"
    assert prep.nettoyer_marque("RENEAULT CLIO DIESEL") == "Renault"
    assert prep.nettoyer_marque("Volswagen Jetta 2018") == "Volkswagen"


def test_marque_repli_modeles_v4():
    assert prep.nettoyer_marque("Accent 2021 diesel automatique") == "Hyundai"
    assert prep.nettoyer_marque("T-Roc sans AdBlue automatique") == "Volkswagen"
    assert prep.nettoyer_marque("Arona fin 23") == "Seat"
    assert prep.nettoyer_marque("C4 2022 Diesel") == "Citroën"
    assert prep.nettoyer_marque("Giulietta automatique") == "Alfa Romeo"
    assert prep.nettoyer_marque("GLC coupé 300de AMG Line") == "Mercedes-Benz"
    assert prep.nettoyer_marque("Bébé Velar Rdinamic") == "Land Rover"


def test_modele_norm():
    assert prep.modele_norm("Logan 1.5 dCi") == "Logan"
    assert prep.modele_norm("208 essence") == "208"
    assert prep.modele_norm(None) is None


def test_ville_region_v2():
    # Villes fréquentes ajoutées au mapping V2
    assert prep.normaliser_ville("Mohammedia") == "Casablanca-Settat"
    assert prep.normaliser_ville("Khouribga") == "Béni Mellal-Khénifra"
    assert prep.normaliser_ville("Taza") == "Fès-Meknès"
    assert prep.normaliser_ville("Tan-Tan") == "Guelmim-Oued Noun"
    assert prep.normaliser_ville("Boujdour") == "Laâyoune-Sakia El Hamra"


# ---------- V3 (audits C2/C4/C7/E2) ----------

def test_es_semara_et_assa_regions():
    # E2 : Es-Semara rattachée à Laâyoune-Sakia El Hamra (et non Guelmim), Assa ajoutée
    assert prep.normaliser_ville("Es-Semara") == "Laâyoune-Sakia El Hamra"
    assert prep.normaliser_ville("Assa") == "Guelmim-Oued Noun"


def test_masquer_telephones():
    # C2 : numéros marocains masqués avant toute analyse de texte
    assert "0612345678" not in prep.masquer_telephones("Dacia Sandero 2020 0612345678 urgent")
    assert "0600000000" not in prep.masquer_telephones("appelez 06 00 00 00 00")
    assert "+212600000000" not in prep.masquer_telephones("tel +212600000000")
    assert prep.masquer_telephones("Dacia Sandero 2020 Diesel") == "Dacia Sandero 2020 Diesel"
    assert prep.masquer_telephones(None) is None


def test_extraire_modele_norm():
    # C7/V4 : extraction robuste (marque, stopwords, villes, années, noms composés, préfixes)
    assert prep.extraire_modele_norm("Dacia Sandero 2020 Diesel", "Dacia") == "Sandero"
    assert prep.extraire_modele_norm("Mercedes-Benz Classe A 2020", "Mercedes-Benz") == "Classe_A"
    assert prep.extraire_modele_norm("Peugeot 2008 essence", "Peugeot") == "2008"
    assert prep.extraire_modele_norm("Range Rover Sport 2019", "Land Rover") == "Range_Rover"
    assert prep.extraire_modele_norm("BMW Série 5 2020", "BMW") == "Serie_5"
    assert prep.extraire_modele_norm("Volkswagen Tiguan 2020", "Volkswagen") == "Tiguan"
    # un mot de ville ou un mot creux ne devient jamais un modèle
    assert prep.extraire_modele_norm("Casablanca Diesel 2020", "Dacia") is None
    assert prep.extraire_modele_norm("Voiture Diesel 2020", "Dacia") is None
    # marque absente : déduite du sujet si possible, sinon None
    assert prep.extraire_modele_norm("Renault Clio 4 essence") == "Clio"
    assert prep.extraire_modele_norm(None, "Dacia") is None
    # V4 : préfixes de listing / vendeur / emoji
    assert prep.extraire_modele_norm("1821 - Nissan Juke 2021 expertisée", "Nissan") == "Juke"
    assert prep.extraire_modele_norm("Stellantis - RENAULT Clio - 2025", "Renault") == "Clio"
    assert prep.extraire_modele_norm("1ère main MERCEDES CLS 400d", "Mercedes-Benz") == "Cls"
    assert prep.extraire_modele_norm("Belle Citroën C3", "Citroën") == "C3"
    assert prep.extraire_modele_norm("T-Roc sans AdBlue automatique", "Volkswagen") == "T-Roc"
