"""Tests du modèle V3 (chapitres 5-6) : chargement, prédiction, gate qualité hold-out.

Le split groupé est reproduit à l'identique de train_models.py (même population,
même seed, même clé de groupe via scripts/common.py) : le modèle livré est ajusté
sur le train de ce split, le hold-out est donc un vrai jeu jamais vu pour le modèle
livré, sans quasi-doublon partagé entre train et test (audit C3).
"""

import json
import sys
from pathlib import Path

import joblib
import pandas as pd
import pytest
from sklearn.metrics import mean_absolute_error, r2_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from common import load_config, split_groupes  # noqa: E402

CFG = load_config(ROOT / "config.yaml")
PROCESSED = ROOT / CFG["data"]["processed_file"]
MODEL = ROOT / "models" / "best_model.joblib"
META = ROOT / "models" / "model_metadata.json"
NUM = CFG["model"]["num_features"]
CAT = CFG["model"]["cat_features"]
FEATURES = NUM + CAT
TARGET = CFG["model"]["target"]


@pytest.fixture(scope="module")
def model():
    return joblib.load(MODEL)


@pytest.fixture(scope="module")
def meta():
    return json.loads(META.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def df():
    return pd.read_csv(PROCESSED)


def test_model_file_exists():
    assert MODEL.exists() and META.exists()


def test_metadata_coherente(meta):
    """Métadonnées versionnées : features = config, versions présentes, protocole groupé."""
    assert meta["features"] == FEATURES
    assert meta["num_features"] == NUM and meta["cat_features"] == CAT
    assert meta["target"] == TARGET
    for k in ["scikit-learn", "pandas", "numpy", "python"]:
        assert meta["versions"].get(k), f"version manquante : {k}"
    assert meta["split"]["strategie"] == "group"
    assert meta["split"]["groupes_communs_train_test"] == 0
    assert meta["target_transform"] == CFG["model"].get("target_transform", "log1p")
    assert meta["km_par_an_max"] == CFG["business_rules"]["km_par_an_max"]


def test_model_predicts(model, df):
    X = df[FEATURES].head(50)
    y_pred = model.predict(X)
    assert len(y_pred) == 50
    assert (y_pred > 0).all(), "Prédictions négatives détectées"
    assert (y_pred < 10_000_000).all(), "Prédictions aberrantes (> 10 M MAD)"


def test_quality_gate_holdout(model, df, meta):
    """Reproduit le hold-out scellé (split groupé) et applique le quality gate config."""
    d = df.dropna(subset=[TARGET])  # même population que train_models.charger()
    idx_train, idx_test, groups = split_groupes(d, CFG)
    assert len(idx_train) == meta["n_train"] and len(idx_test) == meta["n_test"]
    assert len(set(groups[idx_train]) & set(groups[idx_test])) == 0, "fuite de groupes"
    X_te, y_te = d[FEATURES].iloc[idx_test], d[TARGET].iloc[idx_test]
    y_pred = model.predict(X_te)
    r2 = r2_score(y_te, y_pred)
    mae = mean_absolute_error(y_te, y_pred)
    # Cohérence avec les métriques publiées à l'entraînement (reproductibilité)
    assert abs(r2 - meta["holdout"]["R2_holdout"]) < 1e-6
    assert abs(mae - meta["holdout"]["MAE_holdout"]) < 1.0
    # Gate + supériorité sur le baseline du même hold-out
    assert r2 >= CFG["quality_gate"]["min_r2_holdout"], f"R2 hold-out {r2:.3f} sous le gate"
    assert mae < meta["holdout"]["MAE_baseline_holdout"]


def test_selection_cv_tracee(meta):
    """La sélection est tracée : candidats comparés en CV groupée, critère MAE."""
    assert len(meta["cv_train"]) >= 5
    noms = {r["modele"] for r in meta["cv_train"]}
    assert "HistGradientBoosting (L1, log1p)" in noms
    assert meta["selection"]["meilleur_candidat"] in noms
    assert meta["selection"]["r2_cv"] >= CFG["quality_gate"]["min_r2_cv"]
