"""Page Modèle & évaluation — métriques, explicabilité, erreurs et segments."""

import base64

import streamlit as st

from core.charts import (
    feature_importance_chart, model_comparison_chart, pred_vs_actual_chart,
    residuals_chart, segment_mae_chart,
)
from core.data import (
    SHAP_PNG, load_evaluation, load_feature_importance, load_holdout_metrics, load_metadata,
    load_metrics, load_predictions, load_quantiles, load_segments,
)
from core.figures import figures
from core.ui import callout, fmt_int, footer, kpi_grid, page_header, section_header

meta = load_metadata()
F = figures()
ev = load_evaluation()
metrics_df = load_metrics()
hold_df = load_holdout_metrics()
imp = load_feature_importance()
segments = load_segments()
predictions = load_predictions()
quantiles = load_quantiles()

page_header(
    "Phases 4 & 5 · Modélisation et évaluation",
    "Modèle, protocole et interprétation",
    "Quatre familles comparées en validation croisée dans le train seul, un hold-out scellé scoré une fois, "
    "une lecture honnête des forces et des limites.",
    icon="cpu",
)

hold = ev.get("holdout", {})
ho = meta.get("holdout", {})
mae = hold.get("mae", ho.get("MAE_holdout", 0))
rmse = hold.get("rmse", ho.get("RMSE_holdout", 0))
r2 = hold.get("r2", ho.get("R2_holdout", 0))
mae_base = hold.get("mae_baseline", ho.get("MAE_baseline_holdout", 0))
gain = (1 - mae / mae_base) * 100 if mae_base else 0
cov = float(ev.get("couverture_80_observee_holdout", quantiles.get("couverture_80_observee_holdout", 0)) or 0)

kpi_grid([
    {"icon": "target", "value": f"{mae:,.0f}".replace(",", " "), "label": "MAE hold-out (MAD)",
     "note": f"médiane des erreurs abs. : {hold.get('mae_mediane_abs', 0):,.0f} MAD".replace(",", " "), "accent": "amber"},
    {"icon": "gauge", "value": f"{rmse:,.0f}".replace(",", " "), "label": "RMSE hold-out (MAD)",
     "note": "pénalise les grosses erreurs"},
    {"icon": "chart", "value": f"{r2:.3f}".replace(".", ","), "label": "R² hold-out",
     "note": "variance expliquée", "accent": "cyan"},
    {"icon": "shield", "value": f"−{gain:.0f} %", "label": "MAE vs baseline médiane",
     "note": f"baseline : {mae_base:,.0f} MAD".replace(",", " "), "accent": "emerald"},
    {"icon": "info", "value": f"{cov * 100:.1f} %".replace(".", ","), "label": "couverture intervalle 80 %",
     "note": "observée sur le hold-out", "accent": "amber"},
], cols=5)

# ------------------------- Comparaison des modèles -------------------------
section_header(
    "Modélisation",
    f"Comparaison des {F['n_familles_cv']} candidats — CV groupée 5 plis (train seul)",
    f"Split groupé 80/20 d'abord ({fmt_int(F['n_train'])} / {fmt_int(F['n_test'])}), CV groupée et recherche aléatoire "
    "dans le train, hold-out testé une seule fois à la fin (aucun quasi-doublon partagé).",
    icon="chart",
)
if not metrics_df.empty:
    col_g, col_t = st.columns([1.1, 1])
    with col_g:
        st.plotly_chart(model_comparison_chart(metrics_df), theme=None, config={"displayModeBar": False})
    with col_t:
        table = metrics_df.copy()
        table["MAE"] = table["MAE"].round(0)
        table["RMSE"] = table["RMSE"].round(0)
        table["R² CV"] = table["R2"].round(3)
        table["MAE (MAD)"] = table["MAE"].astype(int)
        table["RMSE (MAD)"] = table["RMSE"].astype(int)
        table = table.rename(columns={"modele": "Modèle"})[["Modèle", "MAE (MAD)", "RMSE (MAD)", "R² CV"]]
        st.dataframe(
            table, hide_index=True,
            column_config={
                "Modèle": st.column_config.TextColumn(width=170),
                "MAE (MAD)": st.column_config.NumberColumn(format="%,d", width=88),
                "RMSE (MAD)": st.column_config.NumberColumn(format="%,d", width=92),
                "R² CV": st.column_config.NumberColumn(format="%.3f", width=70),
            },
        )
        params = (meta.get("search", {}) or {}).get("meilleurs_parametres", {})
        if params:
            p_txt = " · ".join(f"{k}={v}" for k, v in params.items())
            st.caption(f"Hyperparamètres retenus (recherche aléatoire) : {p_txt}")
        if not hold_df.empty:
            h = hold_df.iloc[0]
            r2_ho = f"{h['R2_holdout']:.3f}".replace(".", ",")
            r2_bl = f"{h['R2_baseline_holdout']:.3f}".replace(".", ",")
            st.caption(
                f"Hold-out (n={fmt_int(int(h['n_test']))}) : MAE {fmt_int(h['MAE_holdout'])} MAD · "
                f"RMSE {fmt_int(h['RMSE_holdout'])} MAD · R² {r2_ho} "
                f"(baseline : MAE {fmt_int(h['MAE_baseline_holdout'])} MAD, R² {r2_bl})."
            )
    callout(
        f"Le modèle livré est un <strong>{meta.get('model_name', 'HistGradientBoosting')}</strong> "
        f"(recherche aléatoire : {len(params)} hyperparamètres optimisés par MAE CV groupée ; "
        "cible log1p + perte L1 retenues en CV). "
        f"Il capture {F['r2'] * 100:.0f} % de la variance brute des prix affichés "
        f"({F['r2_log'] * 100:.0f} % en échelle log1p) : c'est un outil d'ordre de grandeur, "
        "pas une cotation au véhicule près.",
        kind="info", title="Lecture des scores", text_html=True,
    )
else:
    callout("Métriques indisponibles (models/metrics.csv absent).", kind="warn")

# ------------------------- Interprétation -------------------------
section_header(
    "Évaluation & explicabilité",
    "Ce qui fait le prix : permutation et SHAP",
    "Importance par permutation sur variables brutes (hold-out) et synthèse |SHAP| sur les features transformées.",
    icon="sparkles",
)
col_i, col_s = st.columns([1.1, 1])
with col_i:
    if not imp.empty:
        st.plotly_chart(feature_importance_chart(imp), theme=None, config={"displayModeBar": False})
    else:
        callout("Importance des variables indisponible.", kind="warn")
with col_s:
    if SHAP_PNG.exists():
        # Image embarquée en data URI : le point /media de Streamlit n'est pas fiable ici.
        b64 = base64.b64encode(SHAP_PNG.read_bytes()).decode("ascii")
        st.markdown(
            '<figure class="fg-shap">'
            f'<img src="data:image/png;base64,{b64}" alt="Synthèse SHAP : importance moyenne des 25 principales features transformées"/>'
            '<figcaption>SHAP — synthèse |SHAP| moyen (top 25 features transformées), statut « ok » dans les métadonnées.</figcaption>'
            '</figure>',
            unsafe_allow_html=True,
        )
    else:
        callout("Figure SHAP absente (reports/shap_importance.png).", kind="warn")
callout(
    "L'âge/année domine largement, suivi de la marque et de la boîte de vitesses. "
    "<code>age_vehicule</code> et <code>km_par_an</code> sont colinéaires avec <code>annee</code> et "
    "<code>kilometrage</code> : leur importance par permutation est mécaniquement faible et ne signifie pas "
    "qu'elles sont inutiles.",
    kind="info", text_html=True,
)

# ------------------------- Résidus & segments -------------------------
section_header(
    "Analyse d'erreur",
    "Prédiction vs réel, résidus et performance par segment",
    f"Échantillon de 1 500 annonces du hold-out ({fmt_int(F['n_test'])}) pour les nuages ; "
    f"{F['nb_segments']} segments évalués.",
    icon="target",
)
if not predictions.empty:
    col_p, col_r = st.columns(2)
    with col_p:
        st.plotly_chart(pred_vs_actual_chart(predictions), theme=None, config={"displayModeBar": False})
    with col_r:
        st.plotly_chart(residuals_chart(predictions), theme=None, config={"displayModeBar": False})
    st.caption(
        "Nuage en entonnoir : l'erreur absolue croît avec le prix (signature classique des cibles monétaires). "
        "La transformation log1p associée à la perte L1 a été retenue en CV groupée car elle minimise la MAE "
        f"en MAD ; le R² en échelle log1p atteint {F['r2_log']:.3f} sur le hold-out."
    )
else:
    callout("Prédictions hold-out indisponibles (models/holdout_predictions.csv absent).", kind="warn")

if not segments.empty:
    seg_labels = {
        "region": "Région", "tranche_prix": "Tranche de prix (réel)",
        "tranche_prix_predit": "Tranche de prix (prédit)", "energie": "Énergie",
        "boite": "Boîte de vitesses", "marque": "Marque (top)",
    }
    seg_type = st.selectbox(
        "Segment", list(seg_labels.keys()),
        format_func=lambda k: seg_labels.get(k, k), key="seg_type",
    )
    seg_rows = segments[segments["segment_type"] == seg_type].sort_values("n", ascending=False)
    st.plotly_chart(segment_mae_chart(seg_rows.head(12)), theme=None, config={"displayModeBar": False})
    tbl = seg_rows.copy()
    tbl["MAE (MAD)"] = tbl["mae"].round(0).astype(int)
    tbl["RMSE (MAD)"] = tbl["rmse"].round(0).astype(int)
    tbl["Médiane AE (MAD)"] = tbl["median_ae"].round(0).astype(int)
    tbl["Prix médian (MAD)"] = tbl["prix_median"].round(0).astype(int)
    tbl["MAE / médiane (%)"] = tbl["mae_pct_prix_median"].round(1)
    tbl["Segment"] = tbl["segment"]
    tbl["Annonces"] = tbl["n"].astype(int)
    tbl = tbl[["Segment", "Annonces", "MAE (MAD)", "Médiane AE (MAD)", "Prix médian (MAD)", "MAE / médiane (%)"]]
    st.dataframe(
        tbl, hide_index=True, height=420,
        column_config={
            "Segment": st.column_config.TextColumn(width=180),
            "Annonces": st.column_config.NumberColumn(format="%d", width=90),
            "MAE (MAD)": st.column_config.NumberColumn(format="%,d", width=110),
            "Médiane AE (MAD)": st.column_config.NumberColumn(format="%,d", width=140),
            "Prix médian (MAD)": st.column_config.NumberColumn(format="%,d", width=140),
            "MAE / médiane (%)": st.column_config.NumberColumn(format="%.1f", width=130),
        },
    )
    callout(
        "Les segments à petit effectif (Sud, marques rares, véhicules > 600k MAD) ont une MAE élevée : "
        "l'estimation y est moins fiable. Ces métriques sont recalculées sans réentraînement par "
        "<code>scripts/modeling/evaluate_v3.py</code>.",
        kind="warn", text_html=True,
    )

with st.expander("Fiche modèle (model card) — paramètres, features, versions, limites"):
    st.markdown(
        f"""
**Modèle livré** : `{meta.get('model_name')}` (pipeline complet préprocesseur + estimateur)
**Cible** : `{meta.get('target')}` (MAD) · **Transformation** : {meta.get('target_transform')} · **Perte** : {meta.get('loss')}
**Année de référence figée** : {meta.get('reference_year')} · **Split** : {meta.get('split', {}).get('strategie')} (groupes communs train/test : {meta.get('split', {}).get('groupes_communs_train_test')})
**Features** : {', '.join(f'`{f}`' for f in meta.get('features', []))}

**Protocole** : {meta.get('protocol', '')}

**Versions d'entraînement** : {', '.join(f'{k} {v}' for k, v in (meta.get('versions') or {}).items())}

**Limites** : prix affiché ≠ prix de transaction · couverture géographique inégale (Casablanca-Settat {F['part_casablanca_pct']:.1f} %) ·
marque inconnue pour {F['marque_manquante_pct']:.1f} % des annonces (catégorie « Inconnu ») · modèle indicatif, non utilisable comme cotation officielle.
"""
    )
    st.caption(f"Fichiers : models/best_model.joblib · models/model_metadata.json · models/v3_evaluation.json · "
               f"models/segment_metrics.csv · models/residual_quantiles.json")

footer()
