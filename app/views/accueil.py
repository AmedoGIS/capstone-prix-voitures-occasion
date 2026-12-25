"""Page Accueil — synthèse du projet, chiffres clés et aperçu du marché."""

import streamlit as st

from core.charts import region_bars, top_brands_chart, year_trend_chart
from core.data import load_data, load_metrics
from core.figures import figures
from core.geo import region_stats
from core.ui import callout, feature_cards, footer, hero, section_header

df = load_data()
F = figures()
metrics_df = load_metrics()

if df.empty:
    st.warning("Aucune donnée chargée (app/data/voitures_propres.csv absent).")
    st.stop()

ref_year = F["reference_year"]
mae, r2, gain = F["mae"], F["r2"], F["gain_pct"]
raw_lines, lots = F["n_lignes_brutes"], F["lots"]


def _esp(v) -> str:
    return f"{v:,}".replace(",", " ")


def _dec1(v) -> str:
    return f"{v:.1f}".replace(".", ",")


hero(
    "Capstone Data Science & SIG · EHTP · V4",
    "Estimez le prix d'une voiture d'occasion au",
    "Maroc",
    "Plateforme d'estimation et d'exploration du marché de l'occasion, construite sur "
    f"<strong>{_esp(raw_lines)} lignes</strong> d'annonces Avito réellement collectées. "
    f"Un modèle <strong>{F['model_name']}</strong>, des cartes régionales interactives et "
    "une lecture honnête des limites du marché.",
    kpis=[
        {"value": _esp(F["n_annonces"]), "label": "annonces structurées", "accent": "amber"},
        {"value": _esp(raw_lines), "label": "lignes collectées", "accent": ""},
        {"value": str(F["regions"]), "label": "régions couvertes", "accent": "cyan"},
        {"value": f"{mae:,.0f}".replace(",", " "), "label": "MAE hold-out (MAD)", "accent": "amber"},
        {"value": f"{r2:.3f}".replace(".", ","), "label": "R² hold-out", "accent": "cyan"},
    ],
    subtitle_html=True,
)

cta1, cta2, _ = st.columns([1, 1, 3])
with cta1:
    st.page_link("views/estimation.py", label="Estimer un véhicule", icon=":material/calculate:")
with cta2:
    st.page_link("views/carte_regionale.py", label="Ouvrir la carte régionale", icon=":material/map:")

st.write("")
section_header(
    "Comment ça marche",
    "Un projet en 4 étapes, du scraping Avito à la décision",
    "Démarche CRISP-DM (6 phases) : collecte réelle, préparation géographique, modélisation comparée, déploiement web.",
)
feature_cards([
    {"tag": "01 · Collecte", "icon": "database", "title": "Scraping Avito idempotent",
     "text": f"Extraction du JSON embarqué <code>__NEXT_DATA__</code> sur les pages de listing. "
             f"<strong>{_esp(raw_lines)} lignes</strong> en {lots} lots + checkpoint, reprise automatique. "
             "Aucune donnée synthétique.",
     "foot": f"{lots} lots · {F['colonnes']} colonnes structurées"},
    {"tag": "02 · Préparation", "icon": "route", "title": "Nettoyage & géo-enrichissement",
     "text": f"Dédoublonnage par <code>id_annonce</code>, marques validées ({F['marques']} modalités), "
             "ville → 12 régions du Maroc, <code>modele_norm</code>, âge et km/an. "
             f"{F['villes_reference']} villes géocodées ({_dec1(F['couverture_geo_pct'])} % des annonces).",
     "foot": f"{_esp(F['n_annonces'])} annonces propres · {_dec1(F['region_manquante_pct'])} % de régions manquantes"},
    {"tag": "03 · Modélisation", "icon": "cpu", "title": f"{F['n_familles_cv']} candidats comparés, 1 modèle livré",
     "text": f"Baseline médiane, Ridge, RandomForest et variantes HistGradientBoosting (cible log1p, perte L1) "
             "comparées en CV groupée 5 plis dans le train seul (split anti quasi-doublons). "
             f"Recherche aléatoire puis hold-out scellé ({_esp(F['n_test'])} annonces) scoré une fois.",
     "foot": f"MAE {mae:,.0f} MAD · gain {gain:.0f} % vs baseline".replace(",", " ")},
    {"tag": "04 · Déploiement", "icon": "map", "title": "Application web complète",
     "text": "Estimation instantanée avec intervalle 80 % conditionnel à la bande de prix, carte choroplèthe "
             "régionale filtrable (prix médian ou écart au national), carte des points de vente Leaflet + "
             "markercluster, historique des prix par millésime (Plotly).",
     "foot": "Streamlit · Plotly · Leaflet · FastAPI"},
], text_html=True)

st.write("")
section_header(
    "Le marché en un coup d'œil",
    "Prix par millésime et disparités régionales",
    f"Données réelles de la collecte ({F['date_collecte']}) — un instantané, pas une série temporelle de scraping.",
    icon="chart",
)
col_a, col_b = st.columns([1.15, 1])
with col_a:
    st.plotly_chart(year_trend_chart(df, ref_year), theme=None, config={"displayModeBar": False})
with col_b:
    res = region_stats(df)
    st.plotly_chart(region_bars(res["stats"], "prix_median"), theme=None, config={"displayModeBar": False})

col_c, col_d = st.columns([1, 1.15])
with col_c:
    st.plotly_chart(top_brands_chart(df, 10), theme=None, config={"displayModeBar": False})
with col_d:
    callout(
        f"La collecte est un <strong>instantané</strong> ({F['date_collecte']}). Les graphiques « historique » "
        "représentent le prix médian par <strong>année de mise en circulation</strong> (millésime), "
        "pas une évolution dans le temps. Le prix affiché sur Avito n'est pas le prix de transaction réel.",
        kind="info", title="Lire les graphiques correctement", text_html=True,
    )
    callout(
        f"Modèle livré : <strong>{F['model_name']}</strong> · "
        "protocole ch. 5 : split groupé 80/20 d'abord (une annonce et ses quasi-doublons dans le même pli), "
        "CV groupée dans le train, hold-out scoré une seule fois. "
        f"Gain de MAE vs baseline : <strong>{gain:.0f} %</strong>.",
        kind="ok", title="Protocole d'évaluation", text_html=True,
    )
    st.page_link("views/modele.py", label="Voir le modèle et l'évaluation", icon=":material/insights:")

footer()
