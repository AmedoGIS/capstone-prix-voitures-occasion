"""Tests du noyau géographique V3 (app/core/geo.py) : alias, filtres, agrégats, points de vente."""

import json
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))
from core.geo import (  # noqa: E402
    REGION_ALIAS, REGION_CENTROIDS, appliquer_filtres, city_points, geo_coverage,
    normalize_city, region_geojson, region_stats,
)

DATA = ROOT / "data" / "processed" / "voitures_propres.csv"
CITIES = ROOT / "app" / "data" / "villes_maroc.csv"
GEOJSON = ROOT / "app" / "maroc_regions.geojson"


@pytest.fixture(scope="module")
def df():
    return pd.read_csv(DATA, dtype={"city_id": str, "area_id": str})


@pytest.fixture(scope="module")
def cities():
    return pd.read_csv(CITIES)


def test_normalize_city():
    assert normalize_city("Casablanca") == "casablanca"
    assert normalize_city("Aït Melloul") == "ait_melloul"
    assert normalize_city("  Beni-Mellal ") == "beni_mellal"
    assert normalize_city("Sidi  Slimane") == "sidi_slimane"
    assert normalize_city(None) is None
    # idempotence
    assert normalize_city(normalize_city("El Jadida")) == normalize_city("El Jadida")


def test_cities_reference(cities):
    assert {"ville_norm", "ville", "region", "latitude", "longitude"} <= set(cities.columns)
    assert len(cities) >= 120, f"Référentiel trop petit : {len(cities)}"
    assert cities["ville_norm"].is_unique
    assert cities["latitude"].between(20.0, 36.5).all()
    assert cities["longitude"].between(-18.0, -0.5).all()
    assert set(cities["region"]) <= set(REGION_CENTROIDS), set(cities["region"]) - set(REGION_CENTROIDS)


def test_geojson_couvert_par_alias():
    geo = json.loads(GEOJSON.read_text(encoding="utf-8"))
    geo_names = {f["properties"]["nom_region"] for f in geo["features"]}
    assert {region_geojson(r) for r in REGION_ALIAS} == geo_names
    assert set(REGION_ALIAS) == set(REGION_CENTROIDS) and len(REGION_CENTROIDS) == 12


def test_region_stats_12_regions(df):
    res = region_stats(df)
    stats = res["stats"]
    attendu = int(df.dropna(subset=["region", "prix_mad"]).shape[0])
    assert len(stats) == 12
    assert int(stats["nb_annonces"].sum()) == attendu
    assert res["national_count"] == attendu
    assert abs(res["national_median"] - df["prix_mad"].median()) < 1e-6
    assert stats["prix_median"].notna().all()


def test_region_stats_filtre_vide(df):
    vide = df.iloc[0:0]
    res = region_stats(vide)
    assert res["national_count"] == 0 and len(res["stats"]) == 12
    assert (res["stats"]["nb_annonces"] == 0).all()


def test_appliquer_filtres(df):
    dacia = appliquer_filtres(df, marque="Dacia")
    assert len(dacia) and (dacia["marque"] == "Dacia").all()
    assert len(appliquer_filtres(df, marque="Toutes")) == len(df)
    diesel = appliquer_filtres(df, energie="Diesel")
    assert (diesel["energie"] == "Diesel").all()
    auto = appliquer_filtres(df, boite="Automatique")
    assert (auto["boite_vitesses"] == "Automatique").all()
    zone = appliquer_filtres(df, annee_min=2018, annee_max=2022)
    assert zone["annee"].dropna().between(2018, 2022).all()
    combo = appliquer_filtres(df, marque="Dacia", modele="Sandero", energie="Diesel")
    assert (combo["marque"] == "Dacia").all() and (combo["modele_norm"] == "Sandero").all()


def test_city_points_couverture(df, cities):
    pts = city_points(df, cities)
    assert len(pts) > 100
    assert int(pts["nb_annonces"].sum()) == int(df.dropna(subset=["region", "prix_mad"]).shape[0])
    geocodees = pts.loc[~pts["est_agregat"], "nb_annonces"].sum()
    assert geocodees / len(df) >= 0.98, f"Couverture géocodée {geocodees / len(df):.1%}"
    assert pts["latitude"].between(20.0, 36.5).all()
    assert pts["longitude"].between(-18.0, -0.5).all()
    agregats = pts[pts["est_agregat"]]
    assert len(agregats) and agregats["ville"].str.startswith("Autres localités").all()
    assert pts["nb_annonces"].is_monotonic_decreasing


def test_city_points_vide(cities):
    vide = pd.DataFrame(columns=["ville", "region", "prix_mad"])
    pts = city_points(vide, cities)
    assert pts.empty and "nb_annonces" in pts.columns


def test_geo_coverage(cities):
    assert geo_coverage(cities)["villes_reference"] == len(cities)
