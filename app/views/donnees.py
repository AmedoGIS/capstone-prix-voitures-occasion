"""Page Données — inventaire, qualité, distributions et exploration (chapitres 3-4)."""

import pandas as pd
import streamlit as st

from core.charts import category_box_chart, correlation_heatmap, histogram_chart
from core.data import load_data, load_metadata
from core.figures import figures
from core.ui import callout, fmt_int, footer, kpi_grid, page_header, section_header

df = load_data()
F = figures()
meta = load_metadata()

if df.empty:
    st.warning("Aucune donnée chargée.")
    st.stop()

ref_year = int(meta.get("reference_year", 2026))

page_header(
    "Phases 2 & 3 · Compréhension et préparation des données",
    "Jeu de données structuré et qualité",
    f"{fmt_int(F['n_annonces'])} annonces Avito réelles, {F['colonnes']} colonnes, {F['regions']} régions. "
    f"Aucune donnée synthétique : collecte brute {fmt_int(F['n_lignes_brutes'])} lignes en {F['lots']} lots, "
    "dédoublonnée et nettoyée par le pipeline reproductible.",
    icon="database",
)

kpi_grid([
    {"icon": "database", "value": fmt_int(len(df)), "label": "annonces structurées", "accent": "amber"},
    {"icon": "route", "value": fmt_int(F['n_lignes_brutes']), "label": "lignes brutes collectées"},
    {"icon": "target", "value": fmt_int(F['annonces_uniques']), "label": "annonces uniques (id_annonce)"},
    {"icon": "map", "value": str(F["regions"]), "label": "régions du Maroc", "accent": "cyan"},
    {"icon": "shield", "value": f"{df['region'].notna().mean() * 100:.1f} %".replace(".", ","), "label": "couverture région", "accent": "emerald"},
], cols=5)

# ------------------------- Inventaire des variables -------------------------
section_header(
    "Inventaire (Chap. 4)",
    "Description dynamique des variables",
    "Rôles, types et intervalles observés calculés sur le jeu réel (aucune valeur codée en dur).",
    icon="table_chart",
)
_roles = {
    "id_annonce": ("Clé", "Texte", "—", "Unique par annonce"),
    "sujet": ("Texte brut", "Texte", "—", "Titre Avito brut"),
    "marque": ("Feature", "Nominal", "—", "Validée (constructeurs), variantes normalisées"),
    "modele": ("Texte brut", "Texte", "—", "Texte libre (non utilisé directement)"),
    "modele_norm": ("Feature (construite)", "Nominal", "—", "Famille extraite du sujet (sans villes ni années)"),
    "prix_mad": ("Cible", "Ratio", "MAD", "Prix affiché ≠ transaction"),
    "annee": ("Feature", "Interval", "Année", "1re mise en circulation"),
    "kilometrage": ("Feature", "Ratio", "km", "Au compteur (>500k = NaN, imputé)"),
    "age_vehicule": ("Feature (construite)", "Ratio", "Année", f"{ref_year} - annee"),
    "km_par_an": ("Feature (construite)", "Ratio", "km/an", "kilometrage / age"),
    "boite_vitesses": ("Feature", "Ordinal", "—", "Manuelle / Automatique"),
    "energie": ("Feature", "Nominal", "—", "Diesel/Essence/Hybride/Électrique/LPG"),
    "ville": ("Feature", "Nominal", "—", "Ville de l'annonce"),
    "region": ("Feature (enrichie)", "Nominal", "—", "Enrichie depuis ville (découpage 2015) ; NaN si ville inconnue"),
    "city_id": ("Identifiant", "Texte", "—", "Code Avito"),
    "area_id": ("Identifiant", "Texte", "—", "Code Avito"),
    "date_collecte": ("Métadonnée", "Datetime", "UTC", "Date scraping"),
    "lien": ("Métadonnée", "Texte", "URL", "URL source (traçabilité)"),
}
rows = []
for col in df.columns:
    role, typ, unit, note = _roles.get(col, ("Feature", "—", "—", ""))
    s = df[col]
    if col in ("id_annonce", "city_id", "area_id"):
        obs = f"{s.nunique()} identifiants uniques"
    elif pd.api.types.is_numeric_dtype(s):
        obs = f"{s.min():,.0f} – {s.max():,.0f}" if s.notna().any() else "—"
    else:
        obs = f"{s.nunique()} modalités"
    rows.append({"Variable": col, "Rôle": role, "Type": typ, "Unité": unit,
                 "Intervalle / Valeurs observés": obs, "Note": note,
                 "Manquantes": int(s.isna().sum())})
st.dataframe(
    pd.DataFrame(rows), hide_index=True, height=420,
    column_config={
        "Variable": st.column_config.TextColumn(width=118),
        "Rôle": st.column_config.TextColumn(width=118),
        "Type": st.column_config.TextColumn(width=72),
        "Unité": st.column_config.TextColumn(width=58),
        "Intervalle / Valeurs observés": st.column_config.TextColumn(width=186),
        "Note": st.column_config.TextColumn(width=286),
        "Manquantes": st.column_config.NumberColumn(format="%d", width=82),
    },
)

# ------------------------- Qualité -------------------------
section_header(
    "Qualité (Chap. 3 — Verify)",
    "Complétude, doublons et valeurs manquantes",
    "Contrôles mesurés sur le fichier livré.",
    icon="shield",
)
kpi_grid([
    {"icon": "shield", "value": f"{int(df.duplicated('id_annonce').sum()):,}".replace(",", " "),
     "label": "doublons (id_annonce)", "accent": "emerald"},
    {"icon": "info", "value": fmt_int(int(df.isna().sum().sum())),
     "label": "valeurs manquantes (total)"},
    {"icon": "table_chart", "value": str(int((df.isna().sum() > 0).sum())),
     "label": "colonnes avec valeurs manquantes", "accent": "amber"},
    {"icon": "target", "value": f"{(1 - df.isna().sum().sum() / (len(df) * len(df.columns))) * 100:.1f} %".replace(".", ","),
     "label": "complétude globale", "accent": "cyan"},
], cols=4)

missing = df.isna().sum()
missing = missing[missing > 0].sort_values(ascending=False)
if len(missing):
    miss_df = pd.DataFrame({
        "Variable": missing.index,
        "Manquantes": missing.values,
        "%": (missing.values / len(df) * 100).round(2),
    })
    st.dataframe(
        miss_df, hide_index=True,
        column_config={"Variable": st.column_config.TextColumn(width=220),
                       "Manquantes": st.column_config.NumberColumn(format="%d", width=140),
                       "%": st.column_config.NumberColumn(format="%.2f", width=120)},
    )
    st.caption("Les manquantes ne sont pas supprimées : le pipeline impute (médiane numérique, constante « Inconnu » catégorielle).")

# ------------------------- Distributions -------------------------
section_header(
    "Exploration univariée (Chap. 3 — Explore)",
    "Distributions et boîtes à moustaches",
    "Graphiques Plotly calculés côté application sur le jeu réel.",
    icon="chart",
)
num_vars = [c for c in ["prix_mad", "annee", "kilometrage", "age_vehicule", "km_par_an"] if c in df.columns]
col_h, col_c = st.columns([1, 1])
with col_h:
    var_num = st.selectbox("Variable numérique", num_vars, key="don_num")
    st.plotly_chart(histogram_chart(df[var_num], var_num, clip_p99=(var_num == "prix_mad")),
                    theme=None, config={"displayModeBar": False})
with col_c:
    cat_choices = [c for c in ["marque", "energie", "boite_vitesses", "region", "ville"] if c in df.columns]
    cat_labels = {"marque": "Marque", "energie": "Énergie", "boite_vitesses": "Boîte de vitesses",
                  "region": "Région", "ville": "Ville"}
    var_cat = st.selectbox("Variable catégorielle (prix par catégorie, top 8)",
                           cat_choices, format_func=lambda c: cat_labels.get(c, c), key="don_cat")
    st.plotly_chart(category_box_chart(df, var_cat, top_n=8), theme=None, config={"displayModeBar": False})

# Statistiques descriptives numériques
stats_rows = []
for c in num_vars:
    s = df[c].dropna()
    q1v, q3v = s.quantile(0.25), s.quantile(0.75)
    stats_rows.append({
        "Variable": c, "n": len(s), "Moyenne": s.mean(), "Médiane": s.median(), "Écart-type": s.std(),
        "CV": (s.std() / s.mean() if s.mean() else None), "IQR": q3v - q1v,
        "Min": s.min(), "Max": s.max(), "Skewness": s.skew(),
    })
with st.expander("Statistiques descriptives numériques (Mean, Median, Std, IQR, Min, Max, Skew, CV)"):
    st.dataframe(
        pd.DataFrame(stats_rows), hide_index=True,
        column_config={
            "Moyenne": st.column_config.NumberColumn(format="%,.1f"),
            "Médiane": st.column_config.NumberColumn(format="%,.1f"),
            "Écart-type": st.column_config.NumberColumn(format="%,.1f"),
            "CV": st.column_config.NumberColumn(format="%.2f"),
            "IQR": st.column_config.NumberColumn(format="%,.1f"),
            "Min": st.column_config.NumberColumn(format="%,.1f"),
            "Max": st.column_config.NumberColumn(format="%,.1f"),
            "Skewness": st.column_config.NumberColumn(format="%.2f"),
        },
    )

# ------------------------- Corrélations -------------------------
section_header(
    "Relations bivariées",
    "Corrélation de Spearman et cible par catégorie",
    "Robuste aux valeurs extrêmes ; les features construites sont colinéaires avec leurs sources.",
    icon="target",
)
col_corr, col_cat = st.columns([1.1, 1])
with col_corr:
    corr = df[num_vars].corr(method="spearman").round(3)
    st.plotly_chart(correlation_heatmap(corr), theme=None, config={"displayModeBar": False})
with col_cat:
    cat_for_target = [c for c in ["energie", "boite_vitesses", "region"] if c in df.columns]
    if cat_for_target:
        cible_cat = st.selectbox("Médiane de prix par catégorie",
                                 cat_for_target,
                                 format_func=lambda c: {"energie": "Énergie", "boite_vitesses": "Boîte de vitesses",
                                                        "region": "Région"}.get(c, c),
                                 key="don_cible_cat")
        grp = df.groupby(cible_cat)["prix_mad"].median().sort_values(ascending=False).round(0).astype(int)
        grp_df = pd.DataFrame({"Catégorie": grp.index, "Médiane (MAD)": grp.values})
        st.dataframe(
            grp_df, hide_index=True,
            column_config={"Médiane (MAD)": st.column_config.NumberColumn(format="%,d")},
        )
        st.caption(f"Groupes : {fmt_int(df.groupby(cible_cat)['prix_mad'].count().sum())} annonces.")

with st.expander("Aperçu des données (premières 50 lignes)"):
    st.dataframe(df.head(50), hide_index=True)

callout(
    f"Source : annonces publiques Avito Maroc, collecte arrêtée le {F['date_collecte']} par le scraper du projet "
    "(script idempotent, checkpoint). Prix affiché ≠ prix de transaction ; couverture géographique inégale "
    f"(Casablanca-Settat : {F['part_casablanca_pct']:.1f} % des annonces) ; marque inconnue pour "
    f"{F['marque_manquante_pct']:.1f} % des annonces (catégorie « Inconnu »).",
    kind="info",
)
footer()
