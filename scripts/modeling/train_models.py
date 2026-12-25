"""
Entrainement et comparaison de modeles de regression (Phases 4-5, CRISP-DM).
Protocole V3 (audit C3/D2/D5/D7) — conforme au chapitre 5 du cours :
  1. SPLIT GROUPE train/test d'abord (80/20) : une annonce et ses quasi-doublons
     (meme sujet, meme prix, meme annee, meme kilometrage, meme ville) restent
     dans le meme pli — le test n'est touche qu'une fois, a la fin.
  2. Validation croisee GroupKFold DANS le train seul pour comparer les familles
     et les choix de cible/perte (baseline mediane, Ridge, RandomForest,
     HistGradientBoosting brut carre, log1p carre, L1 brut, L1 + log1p).
  3. Recherche aleatoire (RandomizedSearchCV, GroupKFold) sur la meilleure famille,
     dans le train. Critere de selection : MAE (metrique metier), R2 en second.
  4. Score final UNIQUE sur le hold-out, toujours a cote du baseline, erreurs en MAD,
     avec R2 en echelle brute et en echelle log1p.
  5. Interpretation : importance par permutation (groupee par variable brute,
     applicable a tout modele) + tentative SHAP (echec journalise, jamais avale).
  6. Sauvegarde : pipeline joblib + metadonnees versionnees + model card auto (JSON).

Les lignes sans marque/modele/region/energie ne sont PAS exclues : le pipeline
impute (mediane / constante « Inconnu ») — aucune suppression silencieuse (chap. 4).
Entree : data/processed/voitures_propres.csv (prepare_data.py)
Sorties : models/best_model.joblib, models/metrics.csv, models/holdout_metrics.csv,
          models/feature_importance.csv, models/model_metadata.json,
          reports/{feature_importance,shap_importance,pred_vs_reel,residus}.png
Lancement depuis la racine : python scripts/modeling/train_models.py [--config config.yaml]
"""

import argparse
import json
import logging
import os
import platform
import sys

import joblib
import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import __version__ as scipy_version
from sklearn import __version__ as sklearn_version
from sklearn.compose import ColumnTransformer, TransformedTargetRegressor
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import (GroupKFold, RandomizedSearchCV, cross_validate,
                                     train_test_split)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

matplotlib.use("Agg")

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from common import PROJECT_ROOT, load_config, split_groupes  # noqa: E402

LOG = logging.getLogger("train_models")
logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")

SCORING = ["neg_mean_absolute_error", "neg_root_mean_squared_error", "r2"]


def charger(cfg):
    """Charge le jeu structure ; ne supprime que les lignes sans cible (non imputable)."""
    path = PROJECT_ROOT / cfg["data"]["processed_file"]
    df = pd.read_csv(path)
    n0 = len(df)
    df = df.dropna(subset=[cfg["model"]["target"]])
    LOG.info(f"Dataset modelisation : {len(df)} lignes (sur {n0} structurees, "
             f"suppr {n0 - len(df)} sans cible)")
    return df


def construire_preprocesseur(cfg):
    unknown = cfg["model"].get("unknown_category_label", "Inconnu")
    num_pipe = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
    ])
    cat_pipe = Pipeline([
        ("imputer", SimpleImputer(strategy="constant", fill_value=unknown)),
        ("onehot", OneHotEncoder(handle_unknown="ignore",
                                 min_frequency=cfg["model"]["rare_category_min_frequency"],
                                 sparse_output=False)),
    ])
    return ColumnTransformer([
        ("num", num_pipe, cfg["model"]["num_features"]),
        ("cat", cat_pipe, cfg["model"]["cat_features"]),
    ])


def envelopper(pipe, log_target: bool):
    """Enveloppe cible : log1p/expm1 si log_target, sinon identite (meme nommage de params)."""
    if log_target:
        return TransformedTargetRegressor(regressor=pipe, func=np.log1p, inverse_func=np.expm1,
                                          check_inverse=False)
    return TransformedTargetRegressor(regressor=pipe, func=None, inverse_func=None)


def eval_cv(name, model, X, y, cv, groups=None):
    scores = cross_validate(model, X, y, cv=cv, groups=groups, scoring=SCORING, n_jobs=1)
    return {
        "modele": name,
        "MAE": -scores["test_neg_mean_absolute_error"].mean(),
        "MAE_std": scores["test_neg_mean_absolute_error"].std(),
        "RMSE": -scores["test_neg_root_mean_squared_error"].mean(),
        "RMSE_std": scores["test_neg_root_mean_squared_error"].std(),
        "R2": scores["test_r2"].mean(),
        "R2_std": scores["test_r2"].std(),
    }


def main():
    parser = argparse.ArgumentParser(description="Entraînement / évaluation (V3, split groupé)")
    parser.add_argument("--config", default=None, help="Chemin config.yaml (défaut : racine du projet)")
    args = parser.parse_args()
    cfg = load_config(args.config)

    num_features = cfg["model"]["num_features"]
    cat_features = cfg["model"]["cat_features"]
    target = cfg["model"]["target"]
    features = num_features + cat_features
    ev = cfg["evaluation"]
    model_dir = PROJECT_ROOT / "models"
    report_dir = PROJECT_ROOT / "reports"
    model_dir.mkdir(exist_ok=True)
    report_dir.mkdir(exist_ok=True)

    df = charger(cfg)
    X, y = df[features], df[target]

    # --- 1. SPLIT GROUPE D'ABORD (chap. 5 : « The test set is touched once ») ---
    idx_train, idx_test, groups = split_groupes(df, cfg)
    X_train, X_test = X.iloc[idx_train], X.iloc[idx_test]
    y_train, y_test = y.iloc[idx_train], y.iloc[idx_test]
    g_train = groups[idx_train]
    g_test = groups[idx_test]
    groupes_communs = len(set(g_train) & set(g_test))
    if groupes_communs:
        raise RuntimeError(f"Fuite de groupes : {groupes_communs} groupes présents dans train ET test")
    LOG.info(f"Split groupé train/test : {len(X_train)}/{len(X_test)} lignes ; "
             f"{len(set(g_train))}/{len(set(g_test))} groupes ; {groupes_communs} groupe commun")

    # --- 2. COMPARAISON DES FAMILLES PAR CV GROUPEE, DANS LE TRAIN SEUL ---
    cv = GroupKFold(n_splits=ev["n_splits"])
    pre = construire_preprocesseur(cfg)
    p = cfg["model"]["params"]
    hgb_base = dict(p["hist_gradient_boosting"])
    hgb_base.pop("loss", None)
    log_target = cfg["model"].get("target_transform", "log1p") == "log1p"
    loss_retenue = cfg["model"].get("loss", "absolute_error")

    def hgb(loss, logt):
        pipe = Pipeline([("pre", construire_preprocesseur(cfg)),
                         ("reg", HistGradientBoostingRegressor(**hgb_base, loss=loss))])
        return envelopper(pipe, logt)

    modeles = {
        "Baseline (médiane)": Pipeline([("pre", pre), ("reg", DummyRegressor(strategy="median"))]),
        "Ridge (linéaire)": envelopper(Pipeline([("pre", pre), ("reg", Ridge(alpha=p["ridge_alpha"]))]), False),
        "RandomForest": envelopper(Pipeline([("pre", pre), ("reg", RandomForestRegressor(**p["random_forest"]))]), False),
        "HistGradientBoosting (carré, brut)": hgb("squared_error", False),
        "HistGradientBoosting (carré, log1p)": hgb("squared_error", True),
        "HistGradientBoosting (L1, brut)": hgb("absolute_error", False),
        "HistGradientBoosting (L1, log1p)": hgb("absolute_error", True),
    }
    resultats = []
    for nom, m in modeles.items():
        r = eval_cv(nom, m, X_train, y_train, cv, groups=g_train)
        resultats.append(r)
        LOG.info(f"CV groupée train {nom}: MAE={r['MAE']:.0f} RMSE={r['RMSE']:.0f} R2={r['R2']:.3f} (±{r['R2_std']:.3f})")
    res_df = pd.DataFrame(resultats)
    res_df.to_csv(model_dir / "metrics.csv", index=False)
    print("\n=== Comparaison CV groupée 5 plis (train seul) ===")
    print(res_df.to_string(index=False))

    # Sélection : MAE la plus basse (métrique métier), hors baseline.
    candidats = res_df[res_df["modele"] != "Baseline (médiane)"]
    best_nom = candidats.loc[candidats["MAE"].idxmin(), "modele"]
    mae_cv_best = float(candidats["MAE"].min())
    r2_cv_best = float(candidats.loc[candidats["MAE"].idxmin(), "R2"])
    LOG.info(f"Meilleur candidat (CV groupée train, critère MAE) : {best_nom}")

    # --- 3. RECHERCHE ALÉATOIRE SUR LA MEILLEURE FAMILLE (dans le train) ---
    search_info = {"effectuee": False}
    best_model = modeles[best_nom]
    if best_nom.startswith("HistGradientBoosting"):
        dist = {
            "regressor__reg__max_iter": [500, 800],
            "regressor__reg__learning_rate": [0.05, 0.08],
            "regressor__reg__max_depth": [4, 6, None],
            "regressor__reg__min_samples_leaf": [10, 20, 40],
            "regressor__reg__l2_regularization": [0.0, 1.0],
        }
        search_cv = GroupKFold(n_splits=ev["search_cv_splits"])
        search = RandomizedSearchCV(best_model, dist, n_iter=ev["search_n_iter"], cv=search_cv,
                                    scoring="neg_mean_absolute_error",
                                    random_state=ev["random_state"], n_jobs=1)
        search.fit(X_train, y_train, groups=g_train)
        best_model = search.best_estimator_
        search_info = {
            "effectuee": True,
            "famille": best_nom,
            "n_iter": ev["search_n_iter"],
            "cv": f"GroupKFold({ev['search_cv_splits']}) sur le train",
            "meilleurs_parametres": {k.replace("regressor__reg__", ""): (None if v is None else v)
                                     for k, v in search.best_params_.items()},
            "mae_cv_tune": float(-search.best_score_),
        }
        LOG.info(f"Recherche aléatoire {best_nom} : {search.best_params_} "
                 f"(MAE CV groupée train {-search.best_score_:.0f})")

    # --- 4. SCORE FINAL UNIQUE SUR LE HOLD-OUT (test touché une seule fois) ---
    best_model.fit(X_train, y_train)
    ypred = best_model.predict(X_test)
    metrics_holdout = {
        "modele": best_nom,
        "MAE_holdout": mean_absolute_error(y_test, ypred),
        "RMSE_holdout": float(np.sqrt(mean_squared_error(y_test, ypred))),
        "R2_holdout": r2_score(y_test, ypred),
        "R2_log_holdout": r2_score(np.log1p(y_test), np.log1p(np.clip(ypred, 0, None))),
        "n_train": len(X_train),
        "n_test": len(X_test),
        "n_groupes_train": int(len(set(g_train))),
        "n_groupes_test": int(len(set(g_test))),
    }
    # Baseline sur le même hold-out, pour lecture côte-à-côte (chap. 5)
    baseline = Pipeline([("pre", construire_preprocesseur(cfg)), ("reg", DummyRegressor(strategy="median"))])
    baseline.fit(X_train, y_train)
    ypred_base = baseline.predict(X_test)
    metrics_holdout["MAE_baseline_holdout"] = mean_absolute_error(y_test, ypred_base)
    metrics_holdout["R2_baseline_holdout"] = r2_score(y_test, ypred_base)
    pd.DataFrame([metrics_holdout]).to_csv(model_dir / "holdout_metrics.csv", index=False)
    LOG.info(f"Hold-out : MAE={metrics_holdout['MAE_holdout']:.0f} (baseline {metrics_holdout['MAE_baseline_holdout']:.0f}) "
             f"RMSE={metrics_holdout['RMSE_holdout']:.0f} R2={metrics_holdout['R2_holdout']:.3f} "
             f"R2_log={metrics_holdout['R2_log_holdout']:.3f}")

    # Quality gate (chap. 6 : un test qui échoue bloque le déploiement)
    gate = cfg.get("quality_gate", {})
    if r2_cv_best < gate.get("min_r2_cv", 0.0):
        raise RuntimeError(f"Quality gate échoué : R2 CV groupée {r2_cv_best:.3f} "
                           f"< seuil config {gate.get('min_r2_cv')}")
    if metrics_holdout["R2_holdout"] < gate.get("min_r2_holdout", 0.0):
        raise RuntimeError(f"Quality gate échoué : R2 hold-out {metrics_holdout['R2_holdout']:.3f} "
                           f"< seuil config {gate.get('min_r2_holdout')}")
    if metrics_holdout["MAE_holdout"] >= metrics_holdout["MAE_baseline_holdout"]:
        raise RuntimeError("Quality gate échoué : le modèle ne bat pas le baseline médian sur le hold-out")

    # --- 5. INTERPRÉTATION ---
    shap_status = "non_tenté"
    reg = best_model.regressor_.named_steps["reg"]
    # 5a. Importance par permutation, groupée par variable brute (échantillon hold-out)
    rng = np.random.default_rng(cfg["evaluation"]["random_state"])
    idx = rng.choice(len(X_test), size=min(3000, len(X_test)), replace=False)
    perm = permutation_importance(best_model, X_test.iloc[idx], y_test.iloc[idx],
                                  n_repeats=5, random_state=cfg["evaluation"]["random_state"], n_jobs=-1)
    imp = pd.DataFrame({"variable": features, "importance": perm.importances_mean}).sort_values(
        "importance", ascending=False)
    imp.to_csv(model_dir / "feature_importance.csv", index=False)
    plt.figure(figsize=(9, 5))
    plt.barh(imp["variable"][::-1], imp["importance"][::-1], color="#1f77b4")
    plt.xlabel("Baisse du R² (permutation, hold-out)")
    plt.title(f"Importance par permutation (variables brutes) — {best_nom}")
    plt.tight_layout()
    plt.savefig(report_dir / "feature_importance.png", dpi=150)
    plt.close()
    LOG.info("Importance par permutation :\n" + imp.to_string(index=False))

    # 5b. SHAP sur le modèle entraîné (données transformées par le préprocesseur)
    espace_shap = "log1p" if log_target else "MAD"
    try:
        import shap
        pre_fitted = best_model.regressor_.named_steps["pre"]
        Xtr_t = pre_fitted.transform(X_train)
        ohe = pre_fitted.named_transformers_["cat"].named_steps["onehot"]
        feat_names = num_features + list(ohe.get_feature_names_out(cat_features))
        Xshap = np.asarray(Xtr_t[:300])
        # TreeExplainer direct + check_additivity=False : l'API Explainer de shap 0.54
        # ne propage pas ce kwarg (échec constaté en V2) — on calcule les valeurs,
        # puis la synthèse |SHAP| moyen par feature transformée.
        shap_values = shap.TreeExplainer(reg).shap_values(Xshap, check_additivity=False)
        shap_values = np.asarray(shap_values)
        if shap_values.ndim == 3:  # (n_samples, n_features, n_outputs) éventuel
            shap_values = shap_values[:, :, 0]
        mean_abs = np.abs(shap_values).mean(axis=0)
        order = np.argsort(mean_abs)[::-1][:25]
        pd.DataFrame({"feature": [feat_names[i] for i in order],
                      "shap_moyen_abs": mean_abs[order]}).to_csv(
            model_dir / "shap_importance.csv", index=False)
        bg, text_c, slate_c, amber_c = "#121722", "#e2e8f0", "#94a3b8", "#f59e0b"
        fig, ax = plt.subplots(figsize=(7.2, 5.6), facecolor=bg)
        ax.set_facecolor(bg)
        ax.barh([feat_names[i] for i in order][::-1], mean_abs[order][::-1], color=amber_c, height=0.72)
        ax.set_xlabel(f"Valeur SHAP moyenne absolue ({espace_shap})", color=slate_c, fontsize=9)
        ax.set_title(f"SHAP — synthèse |SHAP| moyen (top 25 features transformées)",
                     color=text_c, fontsize=10.5, loc="left", pad=12)
        ax.tick_params(axis="x", colors=slate_c, labelsize=8)
        ax.tick_params(axis="y", colors=text_c, labelsize=7.5)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        for s in ("left", "bottom"):
            ax.spines[s].set_color((1, 1, 1, 0.08))
        ax.grid(axis="x", color=(1, 1, 1, 0.08), linewidth=0.7)
        ax.set_axisbelow(True)
        fig.tight_layout()
        fig.savefig(report_dir / "shap_importance.png", dpi=150, facecolor=bg, bbox_inches="tight")
        plt.close(fig)
        shap_status = "ok"
        LOG.info("SHAP : figure générée (reports/shap_importance.png)")
    except Exception as e:  # jamais avalé silencieusement : journalisé + métadonnée
        shap_status = f"échec: {type(e).__name__}: {e}"[:300]
        LOG.warning(f"SHAP non généré (repli : importance par permutation) — {shap_status}")

    # Figures prédiction vs réel + résidus (hold-out)
    plt.figure(figsize=(6, 6))
    plt.scatter(y_test, ypred, alpha=0.4, s=14, color="#1f77b4", edgecolor="k", linewidth=0.3)
    lo, hi = float(y_test.min()), float(y_test.max())
    plt.plot([lo, hi], [lo, hi], "r--", lw=1, label="y = x")
    plt.xlabel("Prix réel (MAD)"); plt.ylabel("Prix prédit (MAD)")
    plt.title(f"Prédiction vs réel — {best_nom} (hold-out)")
    plt.legend(); plt.tight_layout()
    plt.savefig(report_dir / "pred_vs_reel.png", dpi=150); plt.close()

    residus = np.asarray(y_test) - ypred
    plt.figure(figsize=(6, 5))
    plt.scatter(ypred, residus, alpha=0.4, s=14, color="#1f77b4", edgecolor="k", linewidth=0.3)
    plt.axhline(0, color="r", linestyle="--", lw=1)
    plt.xlabel("Prix prédit (MAD)"); plt.ylabel("Résidus (réel − prédit, MAD)")
    plt.title(f"Analyse des résidus — {best_nom} (hold-out)")
    plt.tight_layout()
    plt.savefig(report_dir / "residus.png", dpi=150); plt.close()

    # --- 6. SAUVEGARDE modèle + métadonnées versionnées ---
    joblib.dump(best_model, model_dir / "best_model.joblib")
    # Copie app/ synchrone (déploiement autonome de l'application)
    (PROJECT_ROOT / "app" / "models").mkdir(parents=True, exist_ok=True)
    joblib.dump(best_model, PROJECT_ROOT / "app" / "models" / "best_model.joblib")

    metadata = {
        "model_name": best_nom,
        "target": target,
        "target_transform": "log1p" if log_target else "none",
        "loss": loss_retenue if best_nom.startswith("HistGradientBoosting") else None,
        "num_features": num_features,
        "cat_features": cat_features,
        "features": features,
        "reference_year": cfg["data"]["reference_year"],
        "km_par_an_max": float(cfg["business_rules"].get("km_par_an_max", 100000)),
        "eur_rate": cfg.get("app", {}).get("eur_rate", 10.7),
        "n_train": int(len(X_train)),
        "n_test": int(len(X_test)),
        "n_total_modelisation": int(len(df)),
        "holdout": {k: (float(v) if isinstance(v, (int, float, np.floating)) else v)
                    for k, v in metrics_holdout.items()},
        "cv_train": res_df.to_dict(orient="records"),
        "search": search_info,
        "selection": {
            "critere": "MAE minimale en CV groupée (train seul), départage par R2",
            "meilleur_candidat": best_nom,
            "mae_cv": mae_cv_best,
            "r2_cv": r2_cv_best,
        },
        "split": {
            "strategie": ev.get("group_split_strategy", "group"),
            "colonnes_groupe": ev.get("group_columns", []),
            "test_size": ev["test_size"],
            "random_state": ev["random_state"],
            "n_groupes_train": int(len(set(g_train))),
            "n_groupes_test": int(len(set(g_test))),
            "groupes_communs_train_test": int(groupes_communs),
        },
        "quality_gate": {
            "min_r2_cv": gate.get("min_r2_cv"),
            "min_r2_holdout": gate.get("min_r2_holdout"),
            "mae_holdout_vs_baseline": "MAE_holdout < MAE_baseline_holdout",
        },
        "shap_status": shap_status,
        "shap_espace": espace_shap,
        "versions": {
            "python": platform.python_version(),
            "scikit-learn": sklearn_version,
            "pandas": pd.__version__,
            "numpy": np.__version__,
            "scipy": scipy_version,
            "joblib": joblib.__version__,
        },
        "protocol": "split groupé 80/20 d'abord (anti quasi-doublons) ; CV GroupKFold 5 plis + "
                    "recherche aléatoire dans le train seul ; hold-out scoré une fois ; "
                    "modèle livré = ajusté sur le train (80 %).",
    }
    with open(model_dir / "model_metadata.json", "w", encoding="utf-8") as f:
        json.dump(metadata, f, ensure_ascii=False, indent=2, default=str)
    with open(PROJECT_ROOT / "app" / "models" / "model_metadata.json", "w", encoding="utf-8") as f:
        json.dump(metadata, f, ensure_ascii=False, indent=2, default=str)
    LOG.info(f"Modèle sauvegardé : {best_nom} (métadonnées versionnées, copie app/ synchrone)")
    print("\n=== Hold-out (score unique) ===")
    print(pd.DataFrame([metrics_holdout]).to_string(index=False))


if __name__ == "__main__":
    main()
