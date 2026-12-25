# Model Card — Plateforme d'estimation des prix des voitures d'occasion (V4.0)

**Projet :** Plateforme d'estimation des prix des voitures d'occasion — Capstone EHTP/GIS, sujet n°1
**Cible :** prix du véhicule en MAD (`prix_mad`) · **Méthodologie :** chapitres 5–6 du cours
**Date :** 25/12/2026 · **Statut :** V4.0 — modèle ré-entraîné sur 36 258 lignes (train 28 998 / hold-out 7 260, split groupé anti quasi-doublons), cible `log1p` + perte L1, règle d'inférence partagée API/app

## 1. Version

| Élément | Valeur |
|---|---|
| Modèle livré | **HistGradientBoostingRegressor** (pipeline : imputation médiane + standardisation + one-hot `min_frequency=50`, `handle_unknown="ignore"`), cible `log1p(prix_mad)`, perte `absolute_error` |
| Hyperparamètres | `max_iter=800`, `learning_rate=0.08`, `max_depth=None`, `min_samples_leaf=20`, `l2_regularization=0.0` (recherche aléatoire, 8 tirages, CV GroupKFold 3 dans le train ; détail `model_metadata.json` → `search`) |
| Features (9) | `annee`, `kilometrage`, `age_vehicule`, `km_par_an`, `marque`, `modele_norm`, `energie`, `boite_vitesses`, `region` |
| Population | `data/processed/voitures_propres.csv` (36 258 lignes, prix ∈ [5 k ; 5 M] MAD) |
| Split | groupé (clé `sujet`, `prix_mad`, `annee`, `kilometrage`, `ville`), 80/20, seed 42 : 28 998 train / 7 260 hold-out, 28 411 / 7 103 groupes, **0 groupe partagé** |
| Inférence | `app/core/domain.py` : `km_par_an` = NaN (âge ≤ 0 ou > 100 000 km/an) → imputation médiane, identique à l'entraînement ; utilisé par l'app et l'API |
| Versions | Python 3.13.18, scikit-learn 1.7.2, pandas 3.0.5, numpy 2.5.1, scipy 1.16.3, joblib 1.5.2 |

## 2. Performance (hold-out scellé, 7 260 lignes, scoré une fois)

| Modèle | MAE CV train | RMSE CV | R² CV | MAE hold-out | R² hold-out |
|---|---:|---:|---:|---:|---:|
| Baseline (médiane) | 98 708 | 219 369 | −0,043 | 97 016 | −0,043 |
| Ridge (α=10) | 67 752 | 191 087 | 0,209 | — | — |
| RandomForest | 57 481 | 184 056 | 0,265 | — | — |
| HGB (carré, brut) | 58 798 | 184 139 | 0,265 | — | — |
| HGB (carré, log1p) | 48 314 | 185 390 | 0,256 | — | — |
| HGB (L1, brut) | 46 042 | 186 247 | 0,249 | — | — |
| **HGB (L1, log1p) — livré** | **45 865** | **186 073** | **0,250** | **43 308** | **0,286** |

Hold-out du modèle livré : **MAE 43 308 MAD · RMSE 176 513 MAD · R² 0,2856 · R² log 0,6296 · MAE médiane 13 052 MAD** (baseline même hold-out : MAE 97 016 MAD). Quality gate config : `min_r2_cv` 0,20 (CV) et `min_r2_holdout` 0,15 (hold-out), lus par `train_models.py` et testés par `pytest`.

**MAE par bande de prix réel** : < 100 k 20 119 (n 1 782) ; 100–200 k 15 069 (3 230) ; 200–350 k 32 553 (1 595) ; 350–600 k 98 594 (448) ; > 600 k 652 692 (205).

## 3. Intervalle de prédiction 80 %

- Méthode : quantiles P10/P90 des résidus **out-of-fold du train** (GroupKFold 5, 28 998 lignes), **par bande de prix prédite** (seuil 50 résidus par bande ; sinon repli global explicite). Prédiction → `[prix + p10_bande, prix + p90_bande]`, borne basse ≥ 0.
- Offsets (MAD) : < 100 k [−17 724 ; +25 240] ; 100–200 k [−23 787 ; +32 943] ; 200–350 k [−51 722 ; +83 617] ; 350–600 k [−100 800 ; +186 844] ; > 600 k [−175 426 ; +482 334].
- Couverture mesurée (hold-out, n = 7 260) : **81,1 %** globale ; par bande prédite : 80,0 % (1 738), 80,8 % (3 418), 82,5 % (1 660), 81,6 % (401), 93,0 % (43 — intervalle conservateur, peu d'exemples).
- Pas de repli silencieux : calibration absente → l'API répond 503 et l'app lève une erreur explicite.
- Vérifications : `tests/test_predict_v3.py` (bornes de bande, couverture par bande), `tests/test_api.py` (parité app/API, âges 0/négatifs).

## 4. Géocodage et cartes

Le jeu ne contient que `ville` (texte). Référentiel de **140 villes** (`data/reference/villes_maroc.csv`, lat/lon WGS84) joint par clé normalisée : **36 027 / 36 258 annonces géocodées (99,4 %)**. Les localités sans coordonnées sont agrégées au centroïde de leur région (« Autres localités »), avec un léger décalage visuel. GeoJSON allégé : `app/maroc_regions.geojson` (0,14 Mo). Ce référentiel n'entre pas dans le modèle : il sert la carte des points de vente et la déduction ville → région.

## 5. Limites et biais

- Prix **affiché** ≠ prix de transaction ; échantillon Avito (offres), Casablanca-Settat 36,2 % ; Sud sous-couvert.
- `marque` inconnue pour **16,6 %** des annonces (contre 22,3 % en V3.1 ; catégorie « Inconnu ») ; `modele_norm` = famille simplifiée.
- Queue droite (> 600 k MAD) mal couverte par le modèle : MAE 652 692 MAD ; intervalle large et conservateur.
- Année de référence figée à 2026 : à réviser si le millésime change (l'app/API lisent `reference_year` dans les métadonnées).
- Usage : ordre de grandeur indicatif, pas une cotation officielle.

## 6. Reproductibilité

`python scripts/run_all.py` (enchaîne préparation, géo, résumé, agrégats API, entraînement, évaluation, synchronisation app/, pytest). Graine 42 partout ; versions consignées dans `model_metadata.json` ; chiffres affichés dans l'app lus depuis `app/models/v3_evaluation.json`, `residual_quantiles.json`, `app/data/dataset_summary.json` via `app/core/figures.py`. CI GitHub Actions (`.github/workflows/ci.yml`) exécute `pytest -q`.

## 7. Fichiers

`models/best_model.joblib`, `models/model_metadata.json`, `models/metrics.csv`, `models/holdout_metrics.csv`, `models/feature_importance.csv`, `models/shap_importance.csv`, `models/v3_evaluation.json`, `models/segment_metrics.csv` (72 segments), `models/residual_quantiles.json`, `models/holdout_predictions.csv`, `models/api_regions_stats.json` ; copies synchronisées dans `app/models/` (`tests/test_sync.py`).
