"""Chargement des ressources de l'application V4 (autonome : app/data, app/models)."""

from __future__ import annotations

import json
from pathlib import Path

import joblib
import pandas as pd
import streamlit as st
import yaml

APP_DIR = Path(__file__).resolve().parents[1]
ROOT = APP_DIR.parent

DATA_FILE = APP_DIR / "data" / "voitures_propres.csv"
CITIES_FILE = APP_DIR / "data" / "villes_maroc.csv"
SUMMARY_FILE = APP_DIR / "data" / "dataset_summary.json"
MODEL_FILE = APP_DIR / "models" / "best_model.joblib"
META_FILE = APP_DIR / "models" / "model_metadata.json"
GEO_FILE = APP_DIR / "maroc_regions.geojson"
CSS_FILE = APP_DIR / "app.css"
VENDOR_DIR = APP_DIR / "vendor" / "leaflet"
CONFIG_FILE = ROOT / "config.yaml"

# V4 : tous les artefacts lus par l'app vivent dans app/ (application autonome).
# Les copies sont produites par scripts/sync_app_copies.py ; tests/test_sync.py vérifie l'égalité.
MODELS_DIR = APP_DIR / "models"
METRICS_FILE = MODELS_DIR / "metrics.csv"
HOLDOUT_METRICS_FILE = MODELS_DIR / "holdout_metrics.csv"
FEATURE_IMPORTANCE_FILE = MODELS_DIR / "feature_importance.csv"
EVAL_V3_FILE = MODELS_DIR / "v3_evaluation.json"
SEGMENTS_FILE = MODELS_DIR / "segment_metrics.csv"
QUANTILES_FILE = MODELS_DIR / "residual_quantiles.json"
PREDICTIONS_FILE = MODELS_DIR / "holdout_predictions.csv"
SHAP_PNG = APP_DIR / "reports" / "shap_importance.png"


@st.cache_data(show_spinner=False)
def load_config() -> dict:
    if CONFIG_FILE.exists():
        with open(CONFIG_FILE, encoding="utf-8") as f:
            return yaml.safe_load(f) or {}
    return {}


def app_cfg() -> dict:
    """Réglages d'affichage de l'app (config.yaml section app, valeurs de repli sûres)."""
    cfg = (load_config().get("app") or {}) if CONFIG_FILE.exists() else {}
    return {
        "map_min_effectif": int(cfg.get("map_min_effectif", 10)),
        "map_faible_effectif": int(cfg.get("map_faible_effectif", 30)),
        "eur_rate": float(cfg.get("eur_rate", 10.7)),
        "default_year": int(cfg.get("default_year", 2020)),
        "default_km": int(cfg.get("default_km", 60000)),
    }


@st.cache_data(show_spinner=False)
def load_data() -> pd.DataFrame:
    if not DATA_FILE.exists():
        return pd.DataFrame(columns=[
            "id_annonce", "sujet", "marque", "modele", "modele_norm", "prix_mad",
            "annee", "kilometrage", "age_vehicule", "km_par_an", "boite_vitesses",
            "energie", "ville", "region", "city_id", "area_id", "date_collecte", "lien",
        ])
    df = pd.read_csv(DATA_FILE, dtype={"city_id": str, "area_id": str})
    return df


@st.cache_data(show_spinner=False)
def load_cities() -> pd.DataFrame:
    if CITIES_FILE.exists():
        return pd.read_csv(CITIES_FILE)
    return pd.DataFrame(columns=["ville_norm", "ville", "region", "latitude", "longitude"])


@st.cache_data(show_spinner=False)
def load_summary() -> dict:
    if SUMMARY_FILE.exists():
        return json.loads(SUMMARY_FILE.read_text(encoding="utf-8"))
    return {}


@st.cache_data(show_spinner=False)
def load_geojson() -> dict:
    return json.loads(GEO_FILE.read_text(encoding="utf-8"))


@st.cache_data(show_spinner=False)
def load_metadata() -> dict:
    if META_FILE.exists():
        return json.loads(META_FILE.read_text(encoding="utf-8"))
    return {}


@st.cache_data(show_spinner=False)
def load_evaluation() -> dict:
    if EVAL_V3_FILE.exists():
        return json.loads(EVAL_V3_FILE.read_text(encoding="utf-8"))
    return {}


@st.cache_data(show_spinner=False)
def load_quantiles() -> dict:
    if QUANTILES_FILE.exists():
        return json.loads(QUANTILES_FILE.read_text(encoding="utf-8"))
    return {}


@st.cache_data(show_spinner=False)
def load_metrics() -> pd.DataFrame:
    return pd.read_csv(METRICS_FILE) if METRICS_FILE.exists() else pd.DataFrame()


@st.cache_data(show_spinner=False)
def load_holdout_metrics() -> pd.DataFrame:
    return pd.read_csv(HOLDOUT_METRICS_FILE) if HOLDOUT_METRICS_FILE.exists() else pd.DataFrame()


@st.cache_data(show_spinner=False)
def load_feature_importance() -> pd.DataFrame:
    return pd.read_csv(FEATURE_IMPORTANCE_FILE) if FEATURE_IMPORTANCE_FILE.exists() else pd.DataFrame()


@st.cache_data(show_spinner=False)
def load_segments() -> pd.DataFrame:
    return pd.read_csv(SEGMENTS_FILE) if SEGMENTS_FILE.exists() else pd.DataFrame()


@st.cache_data(show_spinner=False)
def load_predictions() -> pd.DataFrame:
    return pd.read_csv(PREDICTIONS_FILE) if PREDICTIONS_FILE.exists() else pd.DataFrame()


@st.cache_resource(show_spinner=False)
def load_model():
    if MODEL_FILE.exists():
        return joblib.load(MODEL_FILE)
    return None
