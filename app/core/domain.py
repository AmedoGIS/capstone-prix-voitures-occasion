"""Règles métier partagées entre l'application Streamlit et l'API FastAPI (V4).

Source unique de vérité pour :
  - les 12 régions officielles (+ « Inconnu ») ;
  - le calcul des variables dérivées à l'inférence (`age_vehicule`, `km_par_an`),
    strictement aligné sur `scripts/preprocessing/prepare_data.py` :
    âge <= 0 ou km/an > seuil config -> NaN (imputé par le pipeline sklearn) ;
  - la construction de la ligne de features envoyée au modèle ;
  - l'intervalle de prédiction 80 % conditionnel à la bande de prix prédite.

Module pur (aucune dépendance Streamlit/FastAPI) : il est copié dans l'image API
et importé par `app/core/predict.py` comme par `api/main.py`.
"""

from __future__ import annotations

import math

import pandas as pd

REGIONS = (
    "Casablanca-Settat",
    "Rabat-Salé-Kénitra",
    "Tanger-Tétouan-Al Hoceïma",
    "Fès-Meknès",
    "Marrakech-Safi",
    "Souss-Massa",
    "Oriental",
    "Béni Mellal-Khénifra",
    "Drâa-Tafilalet",
    "Guelmim-Oued Noun",
    "Laâyoune-Sakia El Hamra",
    "Dakhla-Oued Ed-Dahab",
    "Inconnu",
)

REFERENCE_YEAR_DEFAULT = 2026
KM_PAR_AN_MAX_DEFAULT = 100_000.0
FEATURE_COLUMNS = (
    "annee",
    "kilometrage",
    "age_vehicule",
    "km_par_an",
    "marque",
    "modele_norm",
    "energie",
    "boite_vitesses",
    "region",
)


def derived_features(
    annee: int,
    kilometrage: float,
    reference_year: int = REFERENCE_YEAR_DEFAULT,
    km_par_an_max: float = KM_PAR_AN_MAX_DEFAULT,
) -> tuple[float, float]:
    """Variables dérivées identiques à l'entraînement.

    `age_vehicule = reference_year - annee` (peut être <= 0 pour un millésime futur).
    `km_par_an` vaut NaN si l'âge est <= 0 ou si le ratio dépasse `km_par_an_max` :
    le pipeline sklearn l'impute alors avec la médiane apprise sur le train, comme
    pour les lignes correspondantes de `voitures_propres.csv`.
    """
    age = float(int(reference_year) - int(annee))
    km = float(kilometrage)
    if age <= 0:
        return age, math.nan
    km_par_an = km / age
    if km_par_an > float(km_par_an_max):
        return age, math.nan
    return age, km_par_an


def build_feature_frame(
    *,
    annee: int,
    kilometrage: float,
    marque: str,
    modele_norm: str,
    energie: str,
    boite_vitesses: str,
    region: str,
    reference_year: int = REFERENCE_YEAR_DEFAULT,
    km_par_an_max: float = KM_PAR_AN_MAX_DEFAULT,
) -> pd.DataFrame:
    """Ligne de features au format attendu par le pipeline entraîné."""
    age, km_par_an = derived_features(annee, kilometrage, reference_year, km_par_an_max)
    return pd.DataFrame([{
        "annee": int(annee),
        "kilometrage": float(kilometrage),
        "age_vehicule": age,
        "km_par_an": km_par_an,
        "marque": marque,
        "modele_norm": modele_norm,
        "energie": energie,
        "boite_vitesses": boite_vitesses,
        "region": region,
    }], columns=list(FEATURE_COLUMNS))


def prediction_band(prix: float, quantiles: dict | None) -> dict | None:
    """Bande de calibration correspondant au prix prédit, ou None."""
    for bande in (quantiles or {}).get("bandes") or []:
        bmin = float(bande.get("borne_min", 0.0))
        bmax = bande.get("borne_max")
        if prix >= bmin and (bmax is None or prix < float(bmax)):
            return bande
    return None


def prediction_interval(prix: float, quantiles: dict | None) -> tuple[float, float]:
    """Intervalle de prédiction 80 % empirique conditionnel à la bande de prix.

    Lève ValueError si la calibration est absente : aucun repli inventé.
    """
    bande = prediction_band(prix, quantiles)
    if bande is not None:
        return max(0.0, prix + float(bande["p10"])), prix + float(bande["p90"])
    q = (quantiles or {}).get("quantiles_mad", {})
    if "p10" in q and "p90" in q:
        return max(0.0, prix + float(q["p10"])), prix + float(q["p90"])
    raise ValueError("Calibration d'intervalle absente ou incomplète (models/residual_quantiles.json).")
