"""Garde-fou carte choroplèthe V3 (anti-régression V1 : Fès-Meknès non cartographiée).

Vérifie que CHAQUE région du jeu structuré se rattache à un nom du GeoJSON
via REGION_ALIAS de l'app (déplacé dans app/core/geo.py en V3), et que les
12 régions du GeoJSON sont alimentées.
"""

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "app"))
from common import load_config  # noqa: E402
from core.geo import REGION_ALIAS  # noqa: E402


def test_toutes_regions_mappees_sur_geojson():
    cfg = load_config(ROOT / "config.yaml")
    df = pd.read_csv(ROOT / cfg["data"]["processed_file"], usecols=["region"])
    alias = REGION_ALIAS
    geo = json.loads((ROOT / "app" / "maroc_regions.geojson").read_text(encoding="utf-8"))
    geo_names = {f["properties"]["nom_region"] for f in geo["features"]}
    assert len(geo_names) == 12

    regions = set(df["region"].dropna().unique())
    assert len(regions) == 12, f"Régions attendues : 12, trouvées : {len(regions)} ({sorted(regions)})"
    for r in regions:
        cible = alias.get(r, r)
        assert cible in geo_names, f"Région {r!r} -> {cible!r} absente du GeoJSON"
    # Réciproque : chaque polygone du GeoJSON reçoit des données
    assert {alias.get(r, r) for r in regions} == geo_names
