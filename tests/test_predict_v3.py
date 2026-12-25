"""Tests de la logique d'estimation V3 (app/core/predict.py) et des sorties d'évaluation V3."""

import json
import math
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))
from core.domain import build_feature_frame, derived_features, prediction_interval  # noqa: E402
from core.predict import (  # noqa: E402
    default_presets, estimate_price, find_comparables, price_history_df, region_for_city,
)

MODEL = ROOT / "models" / "best_model.joblib"
META = ROOT / "models" / "model_metadata.json"
QUANTILES = ROOT / "models" / "residual_quantiles.json"
EVAL = ROOT / "models" / "v3_evaluation.json"
SEGMENTS = ROOT / "models" / "segment_metrics.csv"
PREDICTIONS = ROOT / "models" / "holdout_predictions.csv"
DATA = ROOT / "data" / "processed" / "voitures_propres.csv"
CITIES = ROOT / "app" / "data" / "villes_maroc.csv"


@pytest.fixture(scope="module")
def model():
    return joblib.load(MODEL)


@pytest.fixture(scope="module")
def meta():
    return json.loads(META.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def quantiles():
    return json.loads(QUANTILES.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def df():
    return pd.read_csv(DATA)


@pytest.fixture(scope="module")
def cities():
    return pd.read_csv(CITIES)


def test_derived_features():
    age, km_an = derived_features(2020, 60000, 2026)
    assert age == 6 and km_an == 10000
    # V4 : âge <= 0 -> km/an NaN (imputé par le pipeline), comme dans prepare_data.py.
    age2, km_an2 = derived_features(2026, 5000, 2026)
    assert age2 == 0 and math.isnan(km_an2)
    age3, km_an3 = derived_features(2027, 5000, 2026)
    assert age3 == -1 and math.isnan(km_an3)
    age4, km_an4 = derived_features(2020, 600001, 2026, km_par_an_max=100000)
    assert age4 == 6 and math.isnan(km_an4)
    age5, km_an5 = derived_features(2020, 600000, 2026, km_par_an_max=100000)
    assert age5 == 6 and km_an5 == 100000  # borne incluse, comme dans prepare_data.py


def test_derived_features_alignees_sur_dataset(df):
    """La règle d'inférence reproduit exactement les colonnes dérivées du jeu."""
    sample = df.dropna(subset=["annee"]).iloc[::211].head(200)
    for _, row in sample.iterrows():
        km = float(row["kilometrage"]) if pd.notna(row["kilometrage"]) else float("nan")
        age, km_an = derived_features(int(row["annee"]), km, 2026, km_par_an_max=100000)
        assert age == pytest.approx(float(row["age_vehicule"]))
        if pd.isna(row["km_par_an"]):
            assert math.isnan(km_an)
        else:
            assert km_an == pytest.approx(float(row["km_par_an"]), rel=1e-12, abs=1e-9)


def test_build_feature_frame_colonnes():
    ligne = build_feature_frame(annee=2020, kilometrage=60000, marque="Dacia",
                                modele_norm="Sandero", energie="Diesel",
                                boite_vitesses="Manuelle", region="Casablanca-Settat")
    assert list(ligne.columns) == ["annee", "kilometrage", "age_vehicule", "km_par_an", "marque",
                                   "modele_norm", "energie", "boite_vitesses", "region"]
    assert len(ligne) == 1


def test_estimate_price_modele_local(model, meta):
    prix, via_api = estimate_price(
        model=model, meta=meta, annee=2020, kilometrage=60000, marque="Dacia",
        modele_norm="Sandero", energie="Diesel", boite_vitesses="Manuelle",
        region="Casablanca-Settat")
    assert via_api is False
    assert 5000 < prix < 5_000_000


def test_estimate_price_sans_modele(meta):
    with pytest.raises(ValueError):
        estimate_price(model=None, meta=meta, annee=2020, kilometrage=60000, marque="Dacia",
                       modele_norm="Sandero", energie="Diesel", boite_vitesses="Manuelle",
                       region="Casablanca-Settat")


def test_prediction_interval(quantiles):
    lo, hi = prediction_interval(150000, quantiles)
    bande = next(b for b in quantiles["bandes"]
                 if 150000 >= b["borne_min"] and (b["borne_max"] is None or 150000 < b["borne_max"]))
    assert lo == max(0.0, 150000 + bande["p10"])
    assert hi == 150000 + bande["p90"]
    assert lo < 150000 < hi
    # pas de repli silencieux : calibration absente -> erreur explicite (audit H3)
    with pytest.raises(ValueError):
        prediction_interval(100000, {})


def test_intervalle_borne_basse_non_negative(quantiles):
    lo, _ = prediction_interval(10000, quantiles)
    assert lo == 0.0


def test_region_for_city(df, cities):
    assert region_for_city(df, "Casablanca", cities) == "Casablanca-Settat"
    assert region_for_city(df, "Ville-Inexistante-XYZ", cities) == "Inconnu"


def test_find_comparables(df):
    comp = find_comparables(df, marque="Dacia", modele_norm="Sandero", annee=2020, kilometrage=60000, n=6)
    assert not comp.empty and len(comp) <= 6
    assert (comp["marque"] == "Dacia").all() and (comp["modele_norm"] == "Sandero").all()
    assert comp["annee"].between(2017, 2023).all()
    assert comp["prix_mad"].notna().all()


def test_price_history_df(df):
    h = price_history_df(df, marque="Dacia", modele="Sandero")
    assert not h.empty
    assert h["annee"].is_monotonic_increasing
    assert h["annee"].between(2000, 2026).all()
    assert (h["nb_annonces"] > 0).all()


def test_default_presets(df):
    presets = default_presets(df)
    assert len(presets) == 4
    for p in presets:
        assert p["marque"] in set(df["marque"])
        assert p["modele_norm"] in set(df.loc[df["marque"] == p["marque"], "modele_norm"])
        assert p["ville"] in set(df["ville"])
        assert p["energie"] in set(df["energie"])
        assert p["boite_vitesses"] in set(df["boite_vitesses"])
        assert 1990 <= p["annee"] <= 2027 and 0 <= p["kilometrage"] <= 500000


# ---------- Sorties d'évaluation V3 (evaluate_v3.py) ----------

def test_evaluation_v3_coherente(meta):
    ev = json.loads(EVAL.read_text(encoding="utf-8"))
    ho = ev["holdout"]
    assert ho["n"] == meta["n_test"]
    assert abs(ho["mae"] - meta["holdout"]["MAE_holdout"]) < 1.0
    assert abs(ho["r2"] - meta["holdout"]["R2_holdout"]) < 1e-6
    assert ho["mae"] < ho["mae_baseline"]
    # couverture mesurée sur le hold-out (calibration faite sur le train, hors échantillon)
    assert 0.75 <= ev["couverture_80_observee_holdout"] <= 0.85
    s = pd.read_csv(SEGMENTS)
    assert ev["nb_segments"] == len(s)
    assert sum(b["n"] for b in ho["mae_par_bande_prix"]) == ho["n"]


def test_quantiles_ordonnes(quantiles, meta):
    q = quantiles["quantiles_mad"]
    assert q["p10"] < q["p25"] < q["p50"] < q["p75"] < q["p90"]
    assert quantiles["n_holdout"] == meta["n_test"]
    assert quantiles["n_calibration"] == meta["n_train"]
    bandes = quantiles["bandes"]
    assert bandes[0]["borne_min"] == 0 and bandes[-1]["borne_max"] is None
    for a, b in zip(bandes, bandes[1:]):
        assert a["borne_max"] == b["borne_min"]
    for b in bandes:
        assert b["p10"] < b["p90"]


def test_predictions_holdout(meta):
    p = pd.read_csv(PREDICTIONS)
    assert len(p) == meta["n_test"]
    assert {"prix_mad", "prediction_mad", "residu_mad", "erreur_abs_mad"} <= set(p.columns)
    assert np.allclose(p["residu_mad"], p["prix_mad"] - p["prediction_mad"], atol=1e-6)
    assert np.allclose(p["erreur_abs_mad"], p["residu_mad"].abs(), atol=1e-6)
    assert (p["prediction_mad"] > 0).all()


def test_segments(meta):
    s = pd.read_csv(SEGMENTS)
    ev = json.loads(EVAL.read_text(encoding="utf-8"))
    assert len(s) == ev["nb_segments"]
    assert {"segment_type", "segment", "n", "mae", "rmse", "median_ae", "prix_median",
            "mae_pct_prix_median"} <= set(s.columns)
    assert set(s["segment_type"]) == {"region", "tranche_prix", "tranche_prix_predit",
                                      "energie", "boite", "marque"}
    assert (s["n"] > 0).all()
    assert (s["mae"] > 0).all()


# ---------- Calibration conditionnelle par bande (audit D3/J2) ----------

def test_calibration_par_bande(quantiles):
    """Chaque bande de prix avec un effectif suffisant a ses propres quantiles et
    une couverture hold-out dans la cible [75 % ; 85 %]."""
    couv = {b["libelle"]: b for b in quantiles["couverture_80_par_bande_holdout"]}
    assert len(couv) >= 4
    for b in quantiles["bandes"]:
        if b["n_calibration"] >= 50:
            assert b["source"] == "bande", f"{b['libelle']} utilise encore les offsets globaux"
    for lib, b in couv.items():
        if b["n"] >= 300:
            assert 0.75 <= b["couverture"] <= 0.85, f"{lib} : couverture {b['couverture']}"
    # les très petits effectifs peuvent sur-couvrir (intervalle conservateur), jamais sous-couvrir
    for lib, b in couv.items():
        assert b["couverture"] >= 0.75, f"{lib} : couverture {b['couverture']}"
