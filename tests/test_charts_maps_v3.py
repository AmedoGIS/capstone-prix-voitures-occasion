"""Tests des graphiques Plotly, des cartes Leaflet/markercluster et des SVG embarqués (V3)."""

import json
import re
import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))
from core import charts  # noqa: E402
from core.geo import REGION_CENTROIDS, city_points, region_stats  # noqa: E402
from core.maps import _assets, build_choropleth_html, build_store_map_html  # noqa: E402
from core.svg import ICON_NAMES, data_uri, get_svg, img, uri  # noqa: E402

DATA = ROOT / "data" / "processed" / "voitures_propres.csv"
CITIES = ROOT / "app" / "data" / "villes_maroc.csv"
GEOJSON = ROOT / "app" / "maroc_regions.geojson"


@pytest.fixture(scope="module")
def df():
    return pd.read_csv(DATA)


@pytest.fixture(scope="module")
def cities():
    return pd.read_csv(CITIES)


@pytest.fixture(scope="module")
def geojson():
    return json.loads(GEOJSON.read_text(encoding="utf-8"))


# ------------------------- Plotly -------------------------

def test_graphiques_plotly(df):
    stats = region_stats(df)["stats"]
    metrics = pd.read_csv(ROOT / "models" / "metrics.csv")
    imp = pd.read_csv(ROOT / "models" / "feature_importance.csv")
    pred = pd.read_csv(ROOT / "models" / "holdout_predictions.csv").head(400)
    seg = pd.read_csv(ROOT / "models" / "segment_metrics.csv")
    seg = seg[seg["segment_type"] == "region"]

    figs = {
        "price_history": charts.price_history_chart(df, 2026, marque="Dacia", modele="Sandero",
                                                    selected_year=2020, estimated_price=150000),
        "year_trend": charts.year_trend_chart(df, 2026),
        "region_bars": charts.region_bars(stats, "prix_median"),
        "region_bars_gap": charts.region_bars(stats, "ecart_national_pct"),
        "region_bars_count": charts.region_bars(stats, "nb_annonces"),
        "top_brands": charts.top_brands_chart(df, 10),
        "model_comparison": charts.model_comparison_chart(metrics),
        "feature_importance": charts.feature_importance_chart(imp),
        "pred_vs_actual": charts.pred_vs_actual_chart(pred),
        "residuals": charts.residuals_chart(pred),
        "histogram": charts.histogram_chart(df["prix_mad"], "prix_mad", clip_p99=True),
        "heatmap": charts.correlation_heatmap(df[["prix_mad", "annee", "kilometrage"]].corr(method="spearman")),
        "box": charts.category_box_chart(df, "energie", top_n=5),
        "gauge": charts.price_position_gauge(150000, 90000, 200000, 160000),
        "segment_mae": charts.segment_mae_chart(seg.head(12)),
    }
    for name, fig in figs.items():
        assert isinstance(fig, go.Figure), name
        assert len(fig.data) > 0, f"Figure vide : {name}"
        assert fig.layout.height and fig.layout.height > 200, name


# ------------------------- Cartes Leaflet -------------------------

def test_assets_leaflet_embarques():
    assets = _assets()
    assert "leaflet" in assets["js"].lower()
    assert "markerClusterGroup" in assets["js"]
    assert ".leaflet-container" in assets["css"]
    assert "url(images/" not in assets["css"]


def test_choroplethe_html(df, geojson):
    res = region_stats(df)
    stats = res["stats"].astype(object).where(pd.notna(res["stats"]), None).to_dict("records")
    html = build_choropleth_html(geojson, stats, "prix_median", res["national_median"],
                                 res["national_count"], "Tous critères confondus", 30)
    assert html.startswith("<!DOCTYPE html>")
    assert "L.geoJSON(GEO" in html and "L.map('map'" in html
    assert "fitBounds" in html
    for token in ["__LEAFLET_CSS__", "__LEAFLET_JS__", "__GEO__", "__STATS__", "__METRIC__",
                  "__CLASSES__", "__LEGEND__", "__FILTERS__"]:
        assert token not in html, token
    geo_names = {f["properties"]["nom_region"] for f in geojson["features"]}
    for name in geo_names:
        assert name in html, f"Région absente de la carte : {name}"
    # 12 régions dans le JSON STATS
    m = re.search(r"var STATS = (\{.*?\});\n", html)
    assert m and len(json.loads(m.group(1))) == 12


def test_choroplethe_ecart_5_classes(df, geojson):
    res = region_stats(df)
    stats = res["stats"].astype(object).where(pd.notna(res["stats"]), None).to_dict("records")
    html = build_choropleth_html(geojson, stats, "ecart_national_pct", res["national_median"],
                                 res["national_count"], "Tous", 30)
    m = re.search(r"var CLASSES = (\[.*?\]);\n", html)
    classes = json.loads(m.group(1))
    assert len(classes) == 5 and classes[-1]["max"] is None
    assert "Écart au national" in html


def test_store_map_html(df, cities, geojson):
    points = city_points(df, cities).to_dict("records")
    points_before = [dict(p) for p in points]
    html = build_store_map_html(points, "prix_median", float(df["prix_mad"].median()),
                                "Tous critères confondus", geojson=geojson, faible_effectif=30)
    assert points == points_before, "build_store_map_html ne doit pas muter ses entrées"
    assert html.startswith("<!DOCTYPE html>")
    assert "L.markerClusterGroup(" in html
    assert "markerClusterGroup" in html and "cluster.addLayer(marker)" in html
    assert "L.divIcon" in html and "pin-price" in html
    for token in ["__LEAFLET_CSS__", "__LEAFLET_JS__", "__POINTS__", "__GEO__", "__LEGEND__",
                  "__NB_POINTS__", "__TOTAL_ADS__"]:
        assert token not in html, token
    m = re.search(r"var POINTS = (\[.*?\]);\n", html)
    assert m
    pts = json.loads(m.group(1))
    assert len(pts) == len(points)
    assert all(p["color"].startswith("#") for p in pts)
    assert all("moyen" in p for p in pts)
    assert sum(p["nb"] for p in pts) == int(df.dropna(subset=["region", "prix_mad"]).shape[0])


def test_store_map_vide(geojson):
    html = build_store_map_html([], "prix_median", float("nan"), "Tous", geojson=geojson)
    assert "Aucun point de vente pour ces critères" in html
    assert "L.markerClusterGroup(" in html


# ------------------------- SVG -------------------------

def test_svg_icones_valides():
    assert "hero" in ICON_NAMES and len(ICON_NAMES) >= 18
    for name in ICON_NAMES:
        svg = get_svg(name)
        assert svg.startswith("<svg") and svg.endswith("</svg>"), name
        assert uri(name).startswith("data:image/svg+xml;base64,")
        assert data_uri(svg) == uri(name)
        assert img(name).startswith("<img src=\"data:image/svg+xml;base64,")


def test_icones_utilisees_par_les_vues_existent():
    used = set()
    for f in list((ROOT / "app" / "views").glob("*.py")) + [ROOT / "app" / "core" / "ui.py"]:
        src = f.read_text(encoding="utf-8")
        used |= set(re.findall(r'icon="([a-z_]+)"', src))
        used |= set(re.findall(r'"icon":\s*"([a-z_]+)"', src))
        used |= set(re.findall(r'img\("([a-z_]+)"', src))
    # icônes passées par les dictionnaires internes de ui.py (kind -> icône)
    used |= {"info", "shield", "sparkles", "gauge", "car", "coins", "target", "logo"}
    manquantes = sorted(i for i in used if i not in ICON_NAMES)
    assert not manquantes, f"Icônes SVG manquantes : {manquantes}"
