"""Page Carte régionale — choroplèthe Leaflet (iframe) des 12 régions, filtrable."""

import numpy as np
import streamlit as st

from core.charts import region_bars
from core.data import app_cfg, load_data, load_geojson, load_metadata
from core.figures import figures
from core.geo import REGION_CENTROIDS, appliquer_filtres, region_stats
from core.maps import build_choropleth_html
from core.ui import callout, fmt_int, footer, kpi_grid, page_header, section_header

df = load_data()
geojson = load_geojson()
meta = load_metadata()
cfg = app_cfg()
F = figures()
ref_year = int(meta.get("reference_year", 2026))

if df.empty:
    st.warning("Aucune donnée chargée.")
    st.stop()

page_header(
    "Composante géospatiale · exigence capstone",
    "Carte choroplèthe du prix médian par région",
    "Prix médian ou écart au prix médian national pour les critères sélectionnés "
    "(marque, modèle, énergie, période). Les 12 régions du découpage 2015 sont couvertes.",
    icon="map",
)

# ------------------------- Critères -------------------------
marques = ["Toutes"] + sorted(df["marque"].dropna().unique().tolist())
energies = ["Toutes"] + sorted(df["energie"].dropna().unique().tolist())

with st.container(border=True):
    f1, f2, f3, f4 = st.columns([1, 1.15, 0.9, 1.25])
    with f1:
        marque = st.selectbox("Marque", marques, key="cr_marque")
    with f2:
        base_modeles = df if marque == "Toutes" else df[df["marque"] == marque]
        vc = base_modeles["modele_norm"].dropna().value_counts()
        modeles = ["Tous les modèles"] + sorted(vc[vc >= 3].index.tolist())
        modele = st.selectbox("Modèle (famille)", modeles, key="cr_modele")
    with f3:
        energie = st.selectbox("Énergie", energies, key="cr_energie")
    with f4:
        annee_min, annee_max = st.slider(
            "Période (année du véhicule)", min_value=1990, max_value=2027,
            value=(1990, 2027), step=1, key="cr_annees",
        )
    metrique_label = st.radio(
        "Indicateur cartographié",
        ["Prix médian (MAD)", "Écart au prix national (%)", "Nombre d'annonces"],
        horizontal=True, key="cr_metrique",
    )

METRIC_MAP = {
    "Prix médian (MAD)": "prix_median",
    "Écart au prix national (%)": "ecart_national_pct",
    "Nombre d'annonces": "nb_annonces",
}
metric = METRIC_MAP[metrique_label]

filtre = appliquer_filtres(
    df, marque=marque, modele=modele, energie=energie,
    annee_min=annee_min, annee_max=annee_max,
)
res = region_stats(filtre)
stats = res["stats"]
national_median = res["national_median"]
national_count = res["national_count"]

parts = []
if marque != "Toutes":
    parts.append(f"Marque : {marque}")
if modele != "Tous les modèles":
    parts.append(f"Modèle : {modele}")
if energie != "Toutes":
    parts.append(f"Énergie : {energie}")
if (annee_min, annee_max) != (1990, 2027):
    parts.append(f"Années : {annee_min}–{annee_max}")
filters_label = " · ".join(parts) if parts else "Tous critères confondus"

if national_count == 0:
    callout("Aucune annonce ne correspond à ces critères. La carte reste affichée en gris "
            "pour montrer la couverture des 12 régions.", kind="warn")
elif national_count < 100:
    callout(f"Échantillon filtré faible ({national_count} annonces) : les prix médians par région "
            "sont instables, à lire avec prudence.", kind="warn", title="Effectif limité")

seuil = int(cfg["map_min_effectif"])
if int((stats["nb_annonces"] < seuil).sum()):
    callout(f"{int((stats['nb_annonces'] < seuil).sum())} région(s) ont moins de {seuil} annonces : "
            "elles ne sont pas retenues pour les KPI « plus/faible chère » et sont signalées sur la carte.",
            kind="warn", title="Effectifs insuffisants")

valides = stats[stats["nb_annonces"] >= seuil].copy()
if len(valides):
    top = valides.sort_values("prix_median", ascending=False).iloc[0]
    low = valides.sort_values("prix_median", ascending=True).iloc[0]
    kpi_grid([
        {"icon": "database", "value": fmt_int(national_count), "label": "annonces filtrées"},
        {"icon": "coins", "value": fmt_int(national_median), "label": "prix médian national (MAD)",
         "accent": "amber"},
        {"icon": "map", "value": top["region_geo"], "label": f"région la plus chère ({fmt_int(top['prix_median'])} MAD)",
         "accent": "rose"},
        {"icon": "route", "value": low["region_geo"], "label": f"région la moins chère ({fmt_int(low['prix_median'])} MAD)",
         "accent": "cyan"},
    ], cols=4)
else:
    kpi_grid([
        {"icon": "database", "value": fmt_int(national_count), "label": "annonces filtrées"},
        {"icon": "coins", "value": "—", "label": "prix médian national (MAD)"},
    ], cols=2)

# ------------------------- Carte choroplèthe (iframe HTML) -------------------------
records = []
for r in stats.to_dict("records"):
    records.append({k: (None if (isinstance(v, float) and np.isnan(v)) else v) for k, v in r.items()})
map_html = build_choropleth_html(
    geojson=geojson, stats=records, metric=metric,
    national_median=(float(national_median) if national_count else float("nan")),
    national_count=int(national_count), filters_label=filters_label,
    faible_effectif=int(cfg["map_faible_effectif"]),
)
st.iframe(map_html, height=640)

st.caption(
    "Survolez une région pour le détail ; le code couleur suit l'indicateur choisi. "
    f"Les régions à faible effectif (< {int(cfg['map_faible_effectif'])} annonces) sont signalées "
    "dans l'infobulle ; en dessous du seuil de fiabilité, la région n'est pas colorée. "
    # V3 (audit C6) : les annonces sans région ne sont pas cartographiées, mais le total est rappelé.
    f"{int(round(F['region_manquante_pct'] * F['n_annonces'] / 100))} annonces sans région "
    "(non localisées) ne figurent pas sur la carte ni dans les totaux régionaux."
)

st.write("")
section_header(
    "Détail régional",
    "Classement et tableau des 12 régions",
    "Même filtre que la carte ; les régions sans annonce sont conservées dans le tableau.",
    icon="chart",
)
if national_count:
    st.plotly_chart(region_bars(stats, metric), theme=None, config={"displayModeBar": False})
else:
    callout("Pas de graphique : aucune annonce pour ces critères.", kind="info")

table = stats.sort_values("prix_median", ascending=False).copy()
table["nb_annonces"] = table["nb_annonces"].astype(int)
table = table.rename(columns={
    "region_geo": "Région (GeoJSON)", "prix_median": "Prix médian (MAD)",
    "prix_moyen": "Prix moyen (MAD)", "ecart_national_pct": "Écart national (%)",
    "nb_annonces": "Annonces",
})
st.dataframe(
    table, hide_index=True, height=430,
    column_config={
        "Région (GeoJSON)": st.column_config.TextColumn(width=180),
        "Prix médian (MAD)": st.column_config.NumberColumn(format="%,.0f", width=130),
        "Prix moyen (MAD)": st.column_config.NumberColumn(format="%,.0f", width=130),
        "Écart national (%)": st.column_config.NumberColumn(format="%+.1f", width=130),
        "Annonces": st.column_config.NumberColumn(format="%d", width=95),
    },
)
st.caption("Écart national = (prix médian régional − prix médian national) / prix médian national × 100.")

callout(
    "Prix affiché Avito ≠ prix de transaction. La région est déduite de la ville de l'annonce "
    f"(mapping ville → {F['regions']} régions, {F['region_manquante_pct']:.1f} % sans région). "
    f"Casablanca-Settat concentre {F['part_casablanca_pct']:.1f} % des annonces : "
    "les régions du Sud ont de faibles effectifs.", kind="info",
)
footer()
