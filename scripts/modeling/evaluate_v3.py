"""Évaluation du modèle livré (complément à train_models.py, sans réentraînement) — V4.

Améliorations V3 (audit D1/D3/F4), calculées sur le hold-out scellé (même split
groupé et même graine que l'entraînement — le modèle livré n'est jamais réajusté ici) :
  1. Prédictions hold-out sauvegardées (models/holdout_predictions.csv) pour les
     graphiques Plotly de l'application (prédit vs réel, résidus).
  2. Intervalle de prédiction 80 % CONDITIONNEL par bande de prix : les quantiles
     des résidus sont calibrés sur les résidus out-of-fold du TRAIN (GroupKFold 5),
     puis la couverture est mesurée sur le hold-out scellé (jamais utilisé pour
     calibrer) -> models/residual_quantiles.json.
  3. Métriques par segment (région, tranche de prix réelle, tranche de prix prédite,
     énergie, boîte, top marques) -> models/segment_metrics.csv.
  4. Synthèse -> models/v3_evaluation.json (lu par l'application et les tests).
  5. Garde-fous explicites (RuntimeError, jamais d'assert muet en -O).

Lancement depuis la racine : python scripts/modeling/evaluate_v3.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GroupKFold

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from common import load_config, split_groupes  # noqa: E402

CFG = load_config()
MODEL_DIR = ROOT / "models"
PARAMS = CFG["model"]
TARGET = PARAMS["target"]
FEATURES = PARAMS["num_features"] + PARAMS["cat_features"]
EV = CFG["evaluation"]

BORNES = [0, 100_000, 200_000, 350_000, 600_000, np.inf]
LIBELLES = ["< 100k MAD", "100–200k MAD", "200–350k MAD", "350–600k MAD", "> 600k MAD"]
MIN_CALIBRATION_BANDE = 50  # la bande > 600k n'a que ~124 résidus OOF : mieux vaut ses propres quantiles
                            # que des offsets globaux (couverture observée 15 % au lieu de ~80 %)


def bande_prix(prix: pd.Series) -> pd.Series:
    """Bande de prix (appliquée au prix prédit pour l'intervalle, au prix réel pour les segments)."""
    return pd.cut(prix, bins=BORNES, labels=LIBELLES, right=False).astype(str)


def segments(df: pd.DataFrame) -> dict[str, pd.Series]:
    """Découpage métier en segments lisibles (aucune donnée modifiée)."""
    return {
        "region": df["region"].fillna("Inconnu"),
        "tranche_prix": bande_prix(df["prix_mad"]),
        "tranche_prix_predit": bande_prix(df["prediction_mad"]),
        "energie": df["energie"].fillna("Inconnu"),
        "boite": df["boite_vitesses"].fillna("Inconnu"),
        "marque": df["marque"].fillna("Inconnu"),
    }


def bandes_json() -> list[dict]:
    out = []
    for i, lib in enumerate(LIBELLES):
        out.append({"libelle": lib, "borne_min": float(BORNES[i]),
                    "borne_max": (None if np.isinf(BORNES[i + 1]) else float(BORNES[i + 1]))})
    return out


def main():
    model = joblib.load(MODEL_DIR / "best_model.joblib")
    meta = json.loads((MODEL_DIR / "model_metadata.json").read_text(encoding="utf-8"))

    df = pd.read_csv(ROOT / CFG["data"]["processed_file"])
    df = df.dropna(subset=[TARGET]).reset_index(drop=True)
    idx_train, idx_test, groups = split_groupes(df, CFG)
    train = df.iloc[idx_train].reset_index(drop=True)
    hold = df.iloc[idx_test].copy().reset_index(drop=True)
    g_train = groups[idx_train]
    y_true = hold[TARGET].to_numpy(dtype=float)
    y_pred = model.predict(hold[FEATURES])
    hold["prediction_mad"] = y_pred
    hold["residu_mad"] = y_true - y_pred
    hold["erreur_abs_mad"] = np.abs(hold["residu_mad"])

    # Garde-fou : le hold-out rejoué doit redonner exactement les métriques publiées.
    r2 = float(r2_score(y_true, y_pred))
    mae = float(mean_absolute_error(y_true, y_pred))
    if abs(r2 - meta["holdout"]["R2_holdout"]) >= 1e-6:
        raise RuntimeError(f"Split hold-out non reproductible (R2 {r2:.6f} vs {meta['holdout']['R2_holdout']:.6f})")
    if abs(mae - meta["holdout"]["MAE_holdout"]) >= 1.0:
        raise RuntimeError(f"MAE hold-out non reproductible ({mae:.2f} vs {meta['holdout']['MAE_holdout']:.2f})")

    # --- Prédictions hold-out (graphiques Plotly de l'app) ---
    cols = ["id_annonce", "marque", "modele_norm", "energie", "boite_vitesses", "region",
            "annee", "kilometrage", "prix_mad", "prediction_mad", "residu_mad", "erreur_abs_mad"]
    hold[cols].to_csv(MODEL_DIR / "holdout_predictions.csv", index=False, encoding="utf-8")

    # --- Calibration de l'intervalle 80 % sur résidus out-of-fold du TRAIN ---
    oof = np.empty(len(train), dtype=float)
    gkf = GroupKFold(n_splits=EV["n_splits"])
    for tr, va in gkf.split(train, groups=g_train):
        m = clone(model)
        m.fit(train.iloc[tr][FEATURES], train[TARGET].iloc[tr])
        oof[va] = m.predict(train.iloc[va][FEATURES])
    y_tr = train[TARGET].to_numpy(dtype=float)
    resid_oof = y_tr - oof
    pred_band_tr = bande_prix(pd.Series(oof))
    pred_band_hold = bande_prix(hold["prediction_mad"])

    qs = [0.05, 0.10, 0.25, 0.50, 0.75, 0.90, 0.95]
    quantiles = {f"p{int(q * 100):02d}": float(np.quantile(resid_oof, q)) for q in qs}
    lo_global, hi_global = quantiles["p10"], quantiles["p90"]

    bandes = []
    for b in bandes_json():
        mask = pred_band_tr == b["libelle"]
        n_b = int(mask.sum())
        if n_b >= MIN_CALIBRATION_BANDE:
            lo_b = float(np.quantile(resid_oof[mask], 0.10))
            hi_b = float(np.quantile(resid_oof[mask], 0.90))
            source = "bande"
        else:
            lo_b, hi_b, source = lo_global, hi_global, "global (effectif insuffisant)"
        bandes.append({**b, "n_calibration": n_b, "p10": lo_b, "p90": hi_b, "source": source})

    offsets = {b["libelle"]: (b["p10"], b["p90"]) for b in bandes}
    bas_h = np.array([offsets[l][0] for l in pred_band_hold])
    haut_h = np.array([offsets[l][1] for l in pred_band_hold])
    couvert = (y_true >= y_pred + bas_h) & (y_true <= y_pred + haut_h)
    couverture = float(np.mean(couvert))
    couv_par_bande = []
    for lib in LIBELLES:
        mask = (pred_band_hold == lib).to_numpy()
        if mask.sum() == 0:
            continue
        couv_par_bande.append({
            "libelle": lib, "n": int(mask.sum()),
            "couverture": round(float(couvert[mask].mean()), 4),
            "offset_bas": float(offsets[lib][0]), "offset_haut": float(offsets[lib][1]),
        })

    resid = {
        "sens": "residu = prix_reel - prix_predit (MAD)",
        "protocole": "quantiles calibrés sur les résidus out-of-fold du train (GroupKFold 5), "
                     "couverture mesurée sur le hold-out scellé (aucune donnée de calibration)",
        "n_calibration": int(len(train)),
        "n_holdout": int(len(hold)),
        "quantiles_mad": quantiles,
        "intervalle_80": {"borne_basse_offset_mad": lo_global, "borne_haute_offset_mad": hi_global},
        "bandes": bandes,
        "couverture_80_observee_holdout": round(couverture, 4),
        "couverture_80_par_bande_holdout": couv_par_bande,
        "note": "Intervalle de prédiction 80 % empirique conditionnel à la bande de prix prédite "
                "(quantiles P10–P90 des résidus out-of-fold du train, par bande).",
    }
    (MODEL_DIR / "residual_quantiles.json").write_text(
        json.dumps(resid, ensure_ascii=False, indent=2), encoding="utf-8")

    # --- Métriques par segment ---
    rows = []
    for seg_type, labels in segments(hold).items():
        tmp = hold.assign(_seg=labels)
        for seg, g in tmp.groupby("_seg"):
            if not isinstance(seg, str) or seg in ("nan", "None"):
                continue
            yt, yp = g[TARGET].to_numpy(float), g["prediction_mad"].to_numpy(float)
            if len(g) < 5:
                continue
            rows.append({
                "segment_type": seg_type,
                "segment": seg,
                "n": int(len(g)),
                "mae": float(mean_absolute_error(yt, yp)),
                "rmse": float(np.sqrt(mean_squared_error(yt, yp))),
                "median_ae": float(np.median(np.abs(yt - yp))),
                "prix_median": float(np.median(yt)),
                "mae_pct_prix_median": float(mean_absolute_error(yt, yp) / np.median(yt) * 100) if np.median(yt) else None,
            })
    seg_df = pd.DataFrame(rows).sort_values(["segment_type", "n"], ascending=[True, False])
    seg_df.to_csv(MODEL_DIR / "segment_metrics.csv", index=False, encoding="utf-8")

    # --- Synthèse V3 ---
    mae_par_bande = []
    for lib in LIBELLES:
        mask = (bande_prix(hold["prix_mad"]) == lib).to_numpy()
        if mask.sum() == 0:
            continue
        mae_par_bande.append({
            "libelle": lib, "n": int(mask.sum()),
            "mae": float(mean_absolute_error(y_true[mask], y_pred[mask])),
            "mae_pct_prix_median": float(mean_absolute_error(y_true[mask], y_pred[mask])
                                        / np.median(y_true[mask]) * 100),
        })
    synth = {
        "version": "V4.0",
        "model_name": meta.get("model_name"),
        "protocol": meta.get("protocol"),
        "holdout": {
            "n": int(len(hold)),
            "mae": mae,
            "rmse": float(np.sqrt(mean_squared_error(y_true, y_pred))),
            "r2": r2,
            "r2_log": float(r2_score(np.log1p(y_true), np.log1p(np.clip(y_pred, 0, None)))),
            "mae_mediane_abs": float(np.median(hold["erreur_abs_mad"])),
            "mae_baseline": float(meta["holdout"]["MAE_baseline_holdout"]),
            "mae_par_bande_prix": mae_par_bande,
        },
        "intervalle_80": resid["intervalle_80"],
        "couverture_80_observee_holdout": resid["couverture_80_observee_holdout"],
        "couverture_80_par_bande_holdout": couv_par_bande,
        "calibration": {"n": int(len(train)), "methode": resid["protocole"]},
        "nb_segments": int(len(seg_df)),
        "fichiers": {
            "predictions": "models/holdout_predictions.csv",
            "quantiles": "models/residual_quantiles.json",
            "segments": "models/segment_metrics.csv",
        },
    }
    (MODEL_DIR / "v3_evaluation.json").write_text(
        json.dumps(synth, ensure_ascii=False, indent=2), encoding="utf-8")

    # Copie des artefacts vers app/ (application autonome, audit L2/F2)
    sys.path.insert(0, str(ROOT / "scripts"))
    from sync_app_copies import sync  # noqa: E402
    maj = sync()
    if maj:
        print(f"\nCopies app/ mises à jour : {', '.join(maj)}")

    print(json.dumps(synth, ensure_ascii=False, indent=2))
    print("\nSegments par région (extrait) :")
    print(seg_df[seg_df["segment_type"] == "region"].head(12).to_string(index=False))


if __name__ == "__main__":
    main()
