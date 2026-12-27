"""Page Points de vente — carte Leaflet + Leaflet.markercluster en iframe HTML."""

import streamlit as st

from core.data import app_cfg, load_cities, load_data, load_geojson
from core.figures import figures
from core.geo import REGION_CENTROIDS, appliquer_filtres, city_points
from core.maps import build_store_map_html
from core.ui import callout, footer, kpi_grid, page_header, section_header

df = load_data()
cities = load_cities()
geojson = load_geojson()
cfg = app_cfg()
F = figures()

if df.empty:
    st.warning("Aucune donnée chargée.")
    st.stop()

page_header(
    "Cartographie interactive · Leaflet + Leaflet.markercluster",
    "Carte des points de vente (annonces par ville)",
    "Chaque marqueur regroupe les annonces Avito d'une ville réelle (marque, volume, prix médian, "
    "écart au prix national). Le clustering regroupe les marqueurs à bas zoom ; cliquez pour dézoomer.",
    icon="store",
)

marques = ["Toutes"] + sorted(df["marque"].dropna().unique().tolist())
energies = ["Toutes"] + sorted(df["energie"].dropna().unique().tolist())
regions = ["Toutes"] + sorted(REGION_CENTROIDS.keys())

with st.container(border=True):
    f1, f2, f3 = st.columns([1, 1, 1.15])
    with f1:
        marque = st.selectbox("Marque", marques, key="ci_marque")
    with f2:
        energie = st.selectbox("Énergie", energies, key="ci_energie")
    with f3:
        region = st.selectbox("Région", regions, key="ci_region")
    metrique_label = st.radio(
        "Couleur des points",
        ["Prix médian (MAD)", "Écart au prix national (%)", "Nombre d'annonces"],
        horizontal=True, key="ci_metrique",
    )

METRIC_MAP = {
    "Prix médian (MAD)": "prix_median",
    "Écart au prix national (%)": "ecart_national_pct",
    "Nombre d'annonces": "nb_annonces",
}
metric = METRIC_MAP[metrique_label]

filtre = appliquer_filtres(df, marque=marque, energie=energie, region=region)
points = city_points(filtre, cities)
national_median = float(filtre["prix_mad"].median()) if len(filtre) else float("nan")

parts = []
if marque != "Toutes":
    parts.append(f"Marque : {marque}")
if energie != "Toutes":
    parts.append(f"Énergie : {energie}")
if region != "Toutes":
    parts.append(f"Région : {region}")
filters_label = " · ".join(parts) if parts else "Tous critères confondus"

n_agregats = int(points["est_agregat"].sum()) if len(points) else 0
if len(points):
    ville_top = points.sort_values("nb_annonces", ascending=False).iloc[0]
    n_villes = int((~points["est_agregat"]).sum())
    total_ads = int(points["nb_annonces"].sum())
    kpi_grid([
        {"icon": "store", "value": f"{n_villes}", "label": "villes géocodées affichées", "accent": "amber"},
        {"icon": "database", "value": f"{total_ads:,}".replace(",", " "), "label": "annonces localisées"},
        {"icon": "map", "value": ville_top["ville"], "label": f"1er pôle ({int(ville_top['nb_annonces']):,} annonces)".replace(",", " "), "accent": "cyan"},
        {"icon": "route", "value": f"{n_agregats}", "label": "agrégats régionaux (villes non géocodées)"},
    ], cols=4)
else:
    kpi_grid([
        {"icon": "store", "value": "0", "label": "point de vente pour ces critères"},
    ], cols=1)

records = points.to_dict("records") if len(points) else []
map_html = build_store_map_html(
    points=records, metric=metric, national_median=national_median,
    filters_label=filters_label, geojson=geojson,
    faible_effectif=int(cfg["map_faible_effectif"]),
)
st.iframe(map_html, height=660)

st.caption(
    f"Référentiel : {F['villes_reference']} villes géocodées ({F['couverture_geo_pct']:.1f} % des annonces). "
    f"Dans le jeu filtré, {n_agregats} agrégat(s) régional(aux) regroupe(nt) les localités sans coordonnées "
    "propres sur le centroïde régional (« Autres localités »). "
    "Un marqueur = un point de vente agrégé (annonces d'une ville), pas une concession officielle."
)

st.write("")
section_header(
    "Top des points de vente",
    "Villes les plus actives du jeu filtré",
    "Tableau trié par volume d'annonces ; mêmes critères et même indicateur que la carte.",
    icon="chart",
)
if len(points):
    table = points.sort_values("nb_annonces", ascending=False).head(15).copy()
    table = table.rename(columns={
        "ville": "Ville / agrégat", "region": "Région", "nb_annonces": "Annonces",
        "prix_median": "Prix médian (MAD)", "prix_moyen": "Prix moyen (MAD)",
        "ecart_national_pct": "Écart national (%)", "est_agregat": "Agrégat régional",
    })
    table = table[["Ville / agrégat", "Région", "Annonces", "Prix médian (MAD)",
                   "Prix moyen (MAD)", "Écart national (%)", "Agrégat régional"]]
    table["Annonces"] = table["Annonces"].astype(int)
    st.dataframe(
        table, hide_index=True, height=420,
        column_config={
            "Prix médian (MAD)": st.column_config.NumberColumn(format="%,.0f"),
            "Prix moyen (MAD)": st.column_config.NumberColumn(format="%,.0f"),
            "Écart national (%)": st.column_config.NumberColumn(format="%+.1f"),
            "Agrégat régional": st.column_config.CheckboxColumn(),
        },
    )
else:
    callout("Aucun point de vente pour ces critères.", kind="warn")

callout(
    "La carte est rendue dans un composant iframe HTML autonome : Leaflet 1.9.4 et "
    "Leaflet.markercluster 1.5.3 sont embarqués dans app/vendor/leaflet (aucune dépendance CDN pour le code). "
    "Fond de carte Esri World Dark Gray Canvas (sans clé API) ; prix affiché ≠ prix de transaction.", kind="info",
)
footer()
