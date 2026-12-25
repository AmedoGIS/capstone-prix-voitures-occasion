"""Tests de qualité des données V2 (chapitres 3-4 du cours).
Vérifie le schéma structuré, les domaines métier (config.yaml) et les garde-fous
anti-régression V1 : marques validées (peu de modalités), régions quasi complètes.
"""

import json
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from common import load_config  # noqa: E402

CFG = load_config(ROOT / "config.yaml")
PROCESSED = ROOT / CFG["data"]["processed_file"]
RULES = CFG["business_rules"]


@pytest.fixture(scope="module")
def df():
    return pd.read_csv(PROCESSED, dtype={"city_id": str, "area_id": str})


def test_file_exists():
    assert PROCESSED.exists(), f"Fichier manquant : {PROCESSED}"


def test_not_empty(df):
    assert len(df) > 0, "Le jeu de données est vide"


def test_schema_v2(df):
    """Schéma V2 : modele_norm présent, anciennes colonnes redondantes absentes."""
    expected = ["id_annonce", "sujet", "marque", "modele", "modele_norm", "prix_mad",
                "annee", "kilometrage", "age_vehicule", "km_par_an", "boite_vitesses",
                "energie", "ville", "region", "city_id", "area_id", "date_collecte", "lien"]
    assert list(df.columns) == expected


def test_no_missing_target(df):
    assert df["prix_mad"].notna().all(), "Des annonces sans prix (cible manquante)"


def test_no_duplicate_ids(df):
    assert not df.duplicated(["id_annonce"]).any(), "Doublons d'id_annonce détectés"


def test_price_range(df):
    prices = df["prix_mad"].dropna()
    assert prices.between(RULES["prix_mad_min"], RULES["prix_mad_max"]).all()


def test_year_range(df):
    years = df["annee"].dropna()
    assert years.between(RULES["annee_min"], RULES["annee_max"]).all()


def test_kilometrage_plausible(df):
    """V2 : km aberrants (> seuil config) mis à NaN en préparation, jamais conservés tels quels."""
    km = df["kilometrage"].dropna()
    assert (km >= 0).all() and (km <= RULES["kilometrage_max_plausible"]).all()


def test_no_missing_key_fields(df):
    assert df["id_annonce"].notna().all()


def test_marques_validees(df):
    """Anti-régression V1 : les marques sont validées (62 en V2, contre 1 182 en V1)."""
    assert df["marque"].nunique() <= 80, f"Trop de modalités marque : {df['marque'].nunique()}"


def test_marque_couverture_v4(df):
    """V4 : le nettoyage des sujets préfixés réduit la part de marque inconnue."""
    assert df["marque"].notna().mean() >= 0.80, f"Couverture marque insuffisante : {df['marque'].notna().mean():.1%}"


def test_region_couverture(df):
    """Anti-régression V1 : région renseignée pour >= 98 % des lignes (V1 : 88,2 %)."""
    taux = df["region"].notna().mean()
    assert taux >= 0.98, f"Couverture région insuffisante : {taux:.1%}"


def test_age_coherent(df):
    """age_vehicule = année de référence figée (config) - annee, pour les lignes datées."""
    ref = CFG["data"]["reference_year"]
    dates = df.dropna(subset=["annee"])
    assert ((ref - dates["annee"]) - dates["age_vehicule"]).abs().max() == 0


def test_km_par_an_borne(df):
    """V3 (audit C4) : km_par_an > seuil config -> NaN, jamais conservé tel quel."""
    km_an = df["km_par_an"].dropna()
    assert (km_an >= 0).all()
    assert (km_an <= RULES["km_par_an_max"]).all()


def test_aucun_telephone_dans_les_textes(df):
    """V3 (audit C2) : aucun numéro marocain ne subsiste dans les sujets."""
    import re
    motif = re.compile(r"(?:\+212|0)[\s.\-]?[5-7](?:[\s.\-]?\d){8}")
    assert not df["sujet"].fillna("").str.contains(motif).any()


def test_modele_norm_borne(df):
    """V3 (audit C7) : extraction robuste -> modalités bornées et libellés propres."""
    modalites = df["modele_norm"].dropna()
    assert modalites.nunique() <= 1500, f"Trop de modalités modele_norm : {modalites.nunique()}"
    interdits = {"À", "Rover", "Serie", "-", "Voiture", "Casablanca", "Mercedes-Benz"}
    assert not (set(modalites) & interdits), set(modalites) & interdits


def test_regions_valides(df):
    """V3 (audit E2) : exactement les 12 régions officielles, aucune valeur hors référentiel."""
    attendu = {
        "Casablanca-Settat", "Rabat-Salé-Kénitra", "Tanger-Tétouan-Al Hoceïma", "Fès-Meknès",
        "Marrakech-Safi", "Souss-Massa", "Oriental", "Béni Mellal-Khénifra", "Drâa-Tafilalet",
        "Guelmim-Oued Noun", "Laâyoune-Sakia El Hamra", "Dakhla-Oued Ed-Dahab",
    }
    assert set(df["region"].dropna()) <= attendu


def test_rapport_preparation_present():
    """V3 (audit C5) : le rapport de préparation est écrit et documente les lignes modifiées."""
    r = json.loads((ROOT / "reports" / "preparation_rapport.json").read_text(encoding="utf-8"))
    assert r["qualite_finale"]["telephones_restants"] == 0
    assert r["qualite_finale"]["modele_norm_modalites"] <= 1500
    assert len(r["etapes"]) >= 5
