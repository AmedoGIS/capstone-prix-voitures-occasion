"""Chiffres de référence lus dans les artefacts (audit K5 : aucun nombre codé en dur).

Toutes les pages de l'application (et le pied de page / la barre latérale) puisent
ici les valeurs publiées : dataset_summary.json, model_metadata.json,
v3_evaluation.json, residual_quantiles.json, reports/preparation_rapport.json.
"""

from __future__ import annotations

import json

import streamlit as st

from .data import APP_DIR, load_evaluation, load_metadata, load_quantiles, load_summary

PREP_REPORT_FILE = APP_DIR / "data" / "preparation_rapport.json"


@st.cache_data(show_spinner=False)
def figures() -> dict:
    summary = load_summary() or {}
    meta = load_metadata() or {}
    ev = load_evaluation() or {}
    q = load_quantiles() or {}
    prep = {}
    if PREP_REPORT_FILE.exists():
        try:
            prep = json.loads(PREP_REPORT_FILE.read_text(encoding="utf-8"))
        except Exception:
            prep = {}

    hold = ev.get("holdout", {}) or {}
    ho = meta.get("holdout", {}) or {}
    mae = float(hold.get("mae") or ho.get("MAE_holdout") or 0.0)
    rmse = float(hold.get("rmse") or ho.get("RMSE_holdout") or 0.0)
    r2 = float(hold.get("r2") or ho.get("R2_holdout") or 0.0)
    r2_log = float(hold.get("r2_log") or ho.get("R2_log_holdout") or 0.0)
    mae_med = float(hold.get("mae_mediane_abs") or 0.0)
    mae_base = float(hold.get("mae_baseline") or ho.get("MAE_baseline_holdout") or 0.0)
    gain = (1 - mae / mae_base) * 100 if mae_base else 0.0
    n = int(summary.get("lignes_structurees") or meta.get("n_total_modelisation") or 0)
    qf = prep.get("qualite_finale", {}) or {}
    prix_median = float(summary.get("prix_median_mad") or 0.0)
    return {
        "n_annonces": n,
        "n_lignes_brutes": int(summary.get("lignes_brutes_lots") or 0),
        "lots": int(summary.get("lots_scrapes") or 0),
        "annonces_uniques": int(summary.get("annonces_uniques") or 0),
        "colonnes": int(summary.get("colonnes_structurees") or 0),
        "regions": int(summary.get("regions_couvertes") or 0),
        "marques": int(summary.get("marques_validees") or 0),
        "villes_reference": int(summary.get("villes_reference") or 0),
        "lignes_geocodees": int(summary.get("lignes_geocodees") or 0),
        "couverture_geo_pct": float(summary.get("couverture_geocodage_pct") or 0.0),
        "region_manquante_pct": (float(summary.get("lignes_region_manquante") or 0) / n * 100) if n else 0.0,
        "part_casablanca_pct": float(summary.get("part_casablanca_pct") or 0.0),
        "date_collecte": summary.get("date_collecte_max") or "",
        "prix_median_mad": prix_median,
        "mae": mae,
        "rmse": rmse,
        "r2": r2,
        "r2_log": r2_log,
        "mae_mediane_abs": mae_med,
        "mae_baseline": mae_base,
        "gain_pct": gain,
        "mae_pct_prix_median": (mae / prix_median * 100) if prix_median else 0.0,
        "n_train": int(meta.get("n_train") or 0),
        "n_test": int(meta.get("n_test") or 0),
        "n_familles_cv": len(meta.get("cv_train") or []),
        "couverture_80_pct": float(ev.get("couverture_80_observee_holdout") or q.get("couverture_80_observee_holdout") or 0.0) * 100,
        "nb_segments": int(ev.get("nb_segments") or 0),
        "marque_manquante_pct": (float(qf.get("marque_manquante") or 0) / n * 100) if n else 0.0,
        "modele_norm_modalites": int(qf.get("modele_norm_modalites") or 0),
        "model_name": meta.get("model_name") or "HistGradientBoosting",
        "reference_year": int(meta.get("reference_year") or 2026),
        "eur_rate": float(meta.get("eur_rate") or 10.7),
        "target_transform": meta.get("target_transform") or "none",
        "loss": meta.get("loss") or "",
    }
