"""Tests d'intégration de l'API FastAPI V3.1 : /health, /predict (intervalle 80 % par bande),
/regions (agrégats précalculés), validations pydantic (audits H1/H2/H3/H4)."""

import json
import math
import sys
from pathlib import Path

import joblib
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "app"))
from api.main import app  # noqa: E402
from core.domain import build_feature_frame  # noqa: E402

client = TestClient(app)

EXEMPLE = {
    "annee": 2020,
    "kilometrage": 60000,
    "marque": "Dacia",
    "modele_norm": "Sandero",
    "energie": "Diesel",
    "boite_vitesses": "Manuelle",
    "region": "Casablanca-Settat",
}


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["modele"]
    assert body["version"] == "4.0.0"
    assert body["compatibilite_versions"] in ("ok", "divergente")
    assert body["sklearn_version"] and body["sklearn_version_serveur"]


def test_predict_ok():
    r = client.post("/predict", json=EXEMPLE)
    assert r.status_code == 200
    body = r.json()
    prix = body["prix_mad_estime"]
    assert 0 < prix < 10_000_000
    iv = body["intervalle_80_mad"]
    assert iv["bas_mad"] <= prix <= iv["haut_mad"]
    assert iv["bas_mad"] >= 0
    # l'intervalle correspond à la bande de prix prédite (calibration conditionnelle)
    quantiles = json.loads((ROOT / "models" / "residual_quantiles.json").read_text(encoding="utf-8"))
    bande = next(b for b in quantiles["bandes"]
                 if prix >= b["borne_min"] and (b["borne_max"] is None or prix < b["borne_max"]))
    assert abs(iv["bas_mad"] - max(0.0, prix + bande["p10"])) < 0.05
    assert abs(iv["haut_mad"] - (prix + bande["p90"])) < 0.05


def test_predict_validation():
    """Année aberrante -> 422 (validation pydantic, domaines métier)."""
    r = client.post("/predict", json={**EXEMPLE, "annee": 1800})
    assert r.status_code == 422


def test_predict_energie_invalide_422():
    r = client.post("/predict", json={**EXEMPLE, "energie": "Disesl"})
    assert r.status_code == 422


def test_predict_boite_invalide_422():
    r = client.post("/predict", json={**EXEMPLE, "boite_vitesses": "Semi-auto"})
    assert r.status_code == 422


def test_predict_region_invalide_422():
    r = client.post("/predict", json={**EXEMPLE, "region": "Atlantide"})
    assert r.status_code == 422


def test_predict_champs_derives_refuses():
    """audit H1 : age_vehicule / km_par_an ne sont plus acceptés (calculés côté serveur)."""
    r = client.post("/predict", json={**EXEMPLE, "age_vehicule": 6, "km_par_an": 10000})
    assert r.status_code == 422


def test_predict_millesime_reference_et_futur():
    """V4 : âge <= 0 -> km_par_an NaN imputé, sans NaN dans la réponse."""
    for annee in (2026, 2027):
        r = client.post("/predict", json={**EXEMPLE, "annee": annee})
        assert r.status_code == 200, (annee, r.text)
        body = r.json()
        assert math.isfinite(body["prix_mad_estime"]) and body["prix_mad_estime"] > 0
        assert body["bande_prix"]
        iv = body["intervalle_80_mad"]
        assert iv["bas_mad"] <= body["prix_mad_estime"] <= iv["haut_mad"]


def test_predict_parite_app_api():
    """V4 : le chemin local (même domaine + modèle) et l'API donnent le même prix."""
    meta = json.loads((ROOT / "models" / "model_metadata.json").read_text(encoding="utf-8"))
    model = joblib.load(ROOT / "models" / "best_model.joblib")
    ligne = build_feature_frame(
        annee=EXEMPLE["annee"], kilometrage=EXEMPLE["kilometrage"],
        marque=EXEMPLE["marque"], modele_norm=EXEMPLE["modele_norm"],
        energie=EXEMPLE["energie"], boite_vitesses=EXEMPLE["boite_vitesses"],
        region=EXEMPLE["region"], reference_year=int(meta["reference_year"]),
        km_par_an_max=float(meta["km_par_an_max"]),
    )
    prix_local = float(model.predict(ligne)[0])
    r = client.post("/predict", json=EXEMPLE)
    assert r.status_code == 200
    assert abs(r.json()["prix_mad_estime"] - prix_local) < 0.05


def test_security_headers():
    r = client.get("/health")
    assert r.headers["x-content-type-options"] == "nosniff"
    assert r.headers["x-frame-options"] == "DENY"
    assert r.headers["referrer-policy"] == "no-referrer"


def test_regions():
    r = client.get("/regions")
    assert r.status_code == 200
    body = r.json()
    assert body["filtre"] == "all"
    assert len(body["regions"]) == 12
    assert body["nb_annonces"] > 30_000
    assert body["prix_median_national"] and body["prix_median_national"] > 0
    regions = {x["region"]: x for x in body["regions"]}
    assert "Grand Casablanca-Settat" in regions
    assert regions["Grand Casablanca-Settat"]["nb_annonces"] > 0
    assert all(x["nb_annonces"] >= 0 for x in body["regions"])
    assert sum(x["nb_annonces"] for x in body["regions"]) == body["nb_annonces"]


def test_regions_filtre():
    r = client.get("/regions", params={"marque": "Dacia"})
    assert r.status_code == 200
    body = r.json()
    assert body["filtre"] == "marque:Dacia"
    assert 0 < body["nb_annonces"] < 36_258
    total = sum(x["nb_annonces"] for x in body["regions"])
    assert total == body["nb_annonces"]


def test_regions_filtre_energie():
    r = client.get("/regions", params={"energie": "Electrique"})
    assert r.status_code == 200
    body = r.json()
    assert body["filtre"] == "energie:Electrique"
    assert 0 < body["nb_annonces"] < 36_258


def test_regions_filtre_inconnu_404():
    r = client.get("/regions", params={"marque": "Marque-Qui-Nexiste-Pas"})
    assert r.status_code == 404
