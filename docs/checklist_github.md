# Checklist de livraison — Plateforme d'estimation des prix des voitures d'occasion (V4.0)

## Publication

- [x] Dépôt GitHub public : https://github.com/AmedoGIS/capstone-prix-voitures-occasion
- [x] Application déployée sur Streamlit Community Cloud : https://capstone-prix-voitures-occasion-bkfbxyocqqmhsurb6dc7mz.streamlit.app/ (fichier d'entrée : `app/app.py`)
- [x] CI GitHub Actions active (`.github/workflows/ci.yml`) : `pytest` à chaque push/PR — dernière exécution verte sur `main`.
- [x] `README.md` à la racine : présentation, résultats, installation, lancement, structure.
- [x] Rapport académique (Markdown et PDF) dans `docs/`.
- [x] `.gitignore` configuré (Python, `__pycache__`, `.venv`, logs, lots bruts volumineux).
- [x] `requirements.txt` épinglé + `requirements-api.txt` minimal.
- [x] Aucune donnée sensible, clé API ni token dans le dépôt.

## Fichiers inclus dans le dépôt

| Catégorie | Fichiers / dossiers |
|---|---|
| Documentation | `README.md`, `TUTORIAL.md`, `docs/rapport.md`, `docs/note_cadrage.md`, `docs/modele_carte.md`, `docs/inventaire_variables.md`, `docs/log_features.md`, `docs/rapport_*.md`, `docs/checklist_github.md`, rapport PDF |
| Données structurées | `data/processed/voitures_propres.csv`, `data/reference/villes_maroc.csv` (lots bruts `data/raw/` non versionnés, re-collectables) |
| Scripts | `scripts/run_all.py`, `scripts/sync_app_copies.py`, `scripts/common.py`, `scripts/scraping/scrape_avito.py`, `scripts/preprocessing/{prepare_data,analyse_prix_manquants,build_dataset_summary,build_api_aggregates}.py`, `scripts/geospatial/{build_city_reference,simplify_geojson}.py`, `scripts/modeling/{train_models,evaluate_v3}.py`, `scripts/testing/cdp_visual_test.py` |
| Modèle | `models/best_model.joblib`, `model_metadata.json`, `metrics.csv`, `holdout_metrics.csv`, `feature_importance.csv`, `shap_importance.csv`, `v3_evaluation.json`, `segment_metrics.csv`, `residual_quantiles.json`, `holdout_predictions.csv`, `api_regions_stats.json` |
| Application | `app/app.py`, `app/app.css`, `app/core/`, `app/views/`, `app/vendor/leaflet/`, `app/maroc_regions.geojson` (0,14 Mo), `app/data/`, `app/models/`, `app/reports/` |
| API | `api/main.py` (4.0.0 : `/health`, `/predict`, `/regions`) |
| Figures / évaluation | `reports/*.png`, `reports/preparation_rapport.json`, `reports/analyse_prix_manquants.json`, `reports/geocodage_villes.json` |
| Config / Docker | `config.yaml`, `.streamlit/config.toml`, `Dockerfile.api`, `Dockerfile.app`, `docker-compose.yml` |

## Vérifications techniques (25/12/2026)

- [x] `scrape_avito.py` paramétré par `config.yaml` (User-Agent identifiant le script, `scrape.log`, 3 tentatives + backoff, `datetime` UTC, dédup par lot) ; tests sur fixtures HTML (`tests/test_scraper.py`).
- [x] `prepare_data.py` régénère le CSV : 36 258 lignes, 18 colonnes, 0 téléphone, rapport de pertes généré (`reports/preparation_rapport.json`).
- [x] `build_city_reference.py` : référentiel de **140 villes**, **99,4 %** des annonces géocodées.
- [x] `train_models.py` ré-entraîne (split groupé, cible log1p + L1, gate `min_r2_cv`/`min_r2_holdout`, SHAP ok) — hold-out MAE 43 308, R² 0,286, R² log 0,630 ; copie `app/models/` synchrone.
- [x] `evaluate_v3.py` rejoue le hold-out à l'identique (garde-fou MAE/R²) et produit l'intervalle 80 % conditionnel par bande (couverture 81,1 %), 72 segments, prédictions, copie `app/`.
- [x] `streamlit run app/app.py` : AppTest des 7 pages + parcours d'estimation, sans exception.
- [ ] `cdp_visual_test.py` : **non rejoué** lors de la dernière vérification (Chromium non relancé) ; dernière exécution documentée en V3.0 : 11/11.
- [x] Modèle chargé et prédiction vérifiée (pytest + API `/predict` avec intervalle + `/regions` + 422/404).
- [x] `pytest -q` : **115 passed** (dont parité app/API, âges 0/négatifs, marques préfixées, immutabilité des cartes, export JSON, synchronisation des copies app/, scraper).
- [x] `docker compose config` valide.
- [ ] Build et démarrage Docker (`docker compose up --build`) non exécutés (démon Docker arrêté dans l'environnement de travail).
