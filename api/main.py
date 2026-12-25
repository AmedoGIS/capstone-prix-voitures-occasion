"""
API de prédiction FastAPI (chapitre 6 du cours : data product containerisé) — V4.0.

Endpoints :
  GET  /health   -> statut, modèle, versions, année de référence (healthcheck Docker)
  POST /predict  -> {prix_mad_estime, intervalle_80_mad, modele, version} pour un véhicule
  GET  /regions  -> prix médian / écart au national par région (12 régions, carte choroplèthe)

Contrat d'entrée : champs bruts du formulaire (marque, modele_norm, energie,
boite_vitesses, region, annee, kilometrage) validés par types énumérés (Literal).
`age_vehicule` et `km_par_an` sont calculés côté serveur via `app/core/domain.py`,
source unique partagée avec l'application : même règle qu'à l'entraînement
(âge <= 0 ou km/an > seuil -> NaN imputé par le pipeline). Ils ne sont pas
acceptés dans la requête (422 sinon).

/regions lit les agrégats précalculés models/api_regions_stats.json :
aucune dépendance au CSV de modélisation au moment de la requête.
L'intervalle 80 % est conditionnel à la bande de prix prédite via `core.domain` :
sans calibration, l'API répond 503 (aucun repli inventé).

Lancement : uvicorn api.main:app --host 0.0.0.0 --port 8000
"""

import json
import logging
import sys
from pathlib import Path
from typing import Literal, Optional

import joblib
import pandas as pd  # noqa: F401  (importé avant sklearn : évite un crash pyarrow sous Windows)
import sklearn
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field

BASE = Path(__file__).resolve().parents[1]
APP_DIR = BASE / "app"
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from core.domain import (  # noqa: E402
    KM_PAR_AN_MAX_DEFAULT, REFERENCE_YEAR_DEFAULT, REGIONS, build_feature_frame,
    prediction_band, prediction_interval,
)

MODEL_PATH = BASE / "models" / "best_model.joblib"
META_PATH = BASE / "models" / "model_metadata.json"
QUANTILES_PATH = BASE / "models" / "residual_quantiles.json"
AGGREGATS_PATH = BASE / "models" / "api_regions_stats.json"

LOG = logging.getLogger("api")

Energie = Literal["Diesel", "Essence", "Hybride", "Electrique", "LPG"]
Boite = Literal["Manuelle", "Automatique"]
Region = Literal[*REGIONS]

app = FastAPI(title="Estimation prix voitures d'occasion — API", version="4.0.0")


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    """En-têtes de durcissement de base pour un service HTTP public."""
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response

_model = None
_meta = {}
_quantiles = None
_agregats = None


def _load():
    global _model, _meta, _quantiles
    if _model is None:
        if not MODEL_PATH.exists():
            raise HTTPException(status_code=503, detail="Modèle non entraîné (models/best_model.joblib absent)")
        _model = joblib.load(MODEL_PATH)
        if META_PATH.exists():
            _meta = json.loads(META_PATH.read_text(encoding="utf-8"))
        if QUANTILES_PATH.exists():
            _quantiles = json.loads(QUANTILES_PATH.read_text(encoding="utf-8"))
        v_modele = (_meta.get("versions") or {}).get("scikit-learn")
        if v_modele and v_modele.split(".")[:2] != sklearn.__version__.split(".")[:2]:
            LOG.warning("Version scikit-learn divergente : modèle=%s, serveur=%s", v_modele, sklearn.__version__)
    return _model, _meta


def _compatibilite_sklearn() -> str:
    v_modele = (_meta.get("versions") or {}).get("scikit-learn")
    if not v_modele:
        return "inconnue"
    return "ok" if v_modele.split(".")[:2] == sklearn.__version__.split(".")[:2] else "divergente"


def _intervalle_80(prix: float) -> dict:
    """Intervalle 80 % conditionnel à la bande de prix prédite (règle partagée)."""
    if not _quantiles:
        raise HTTPException(status_code=503,
                            detail="Calibration d'intervalle absente (models/residual_quantiles.json)")
    try:
        lo, hi = prediction_interval(prix, _quantiles)
    except ValueError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return {"bas_mad": round(lo, 2), "haut_mad": round(hi, 2)}


def _bande_prix(prix: float) -> str | None:
    bande = prediction_band(prix, _quantiles)
    return None if bande is None else str(bande.get("libelle"))


class PredictRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")  # pas de champs dérivés ni inconnus
    annee: int = Field(..., ge=1990, le=2027, description="Année de 1ère mise en circulation")
    kilometrage: float = Field(..., ge=0, le=500000)
    marque: str = Field(..., min_length=1, max_length=60)
    modele_norm: str = Field("Inconnu", max_length=80)
    energie: Energie
    boite_vitesses: Boite
    region: Region = "Inconnu"


@app.get("/health")
def health():
    model, meta = _load()
    return {
        "status": "ok",
        "version": app.version,
        "modele": meta.get("model_name", type(model).__name__),
        "sklearn_version": meta.get("versions", {}).get("scikit-learn"),
        "sklearn_version_serveur": sklearn.__version__,
        "compatibilite_versions": _compatibilite_sklearn(),
        "reference_year": meta.get("reference_year"),
    }


@app.post("/predict")
def predict(req: PredictRequest):
    model, meta = _load()
    ref_year = int(meta.get("reference_year", REFERENCE_YEAR_DEFAULT))
    km_max = float(meta.get("km_par_an_max", KM_PAR_AN_MAX_DEFAULT))
    ligne = build_feature_frame(
        annee=req.annee, kilometrage=req.kilometrage, marque=req.marque,
        modele_norm=req.modele_norm, energie=req.energie,
        boite_vitesses=req.boite_vitesses, region=req.region,
        reference_year=ref_year, km_par_an_max=km_max,
    )
    prix = float(model.predict(ligne)[0])
    return {
        "prix_mad_estime": round(prix, 2),
        "intervalle_80_mad": _intervalle_80(prix),
        "modele": meta.get("model_name"),
        "sklearn_version": meta.get("versions", {}).get("scikit-learn"),
        "reference_year": ref_year,
        "bande_prix": _bande_prix(prix),
        "version": app.version,
    }


@app.get("/regions")
def regions(marque: Optional[str] = None, energie: Optional[str] = None):
    """Prix médian par région (agrégats précalculés, mêmes calculs que la carte de l'app)."""
    global _agregats
    if _agregats is None:
        if not AGGREGATS_PATH.exists():
            raise HTTPException(status_code=503,
                                detail="Agrégats régionaux absents (lancer scripts/preprocessing/build_api_aggregates.py)")
        _agregats = json.loads(AGGREGATS_PATH.read_text(encoding="utf-8"))
    filtres = _agregats.get("filtres", {})
    m = marque if marque and marque not in ("Toutes", "Tous") else None
    e = energie if energie and energie not in ("Toutes", "Tous", "Toutes les énergies") else None
    if m and e:
        cle = f"marque:{m}|energie:{e}"
    elif m:
        cle = f"marque:{m}"
    elif e:
        cle = f"energie:{e}"
    else:
        cle = "all"
    if cle not in filtres:
        raise HTTPException(status_code=404, detail=f"Filtre inconnu : {cle}")
    bloc = filtres[cle]
    return {"version": app.version, "filtre": cle, **bloc}
