# Checklist de dépôt GitHub — Projet Data Science / SIG (EHTP) — V4.0

**Destinataire :** Pr. Abdelhamid Fadil (`fadil@ehtp.ac.ma`) via Teams
**Échéance : 12/12/2026**
**Version vérifiée :** V4.0 (25/12/2026)

---

## Avant le dépôt

- [ ] Dépôt GitHub créé (à faire par l'équipe : `git init` + commit avec votre identité Git, puis push sur github.com — hors périmètre de la passe locale d'audit).
- [ ] Description du dépôt remplie (texte prêt dans le README en tête de dépôt).
- [x] README.md à la racine : présentation, nouveautés V3.1, installation, lancement, structure.
- [x] `.gitignore` configuré (Python, `__pycache__`, `.venv`, logs, lots bruts volumineux ; `audit/` à exclure du premier commit).
- [x] `requirements.txt` épinglé + `requirements-api.txt` minimal (API).
- [x] `state.json` et `PROGRESS.md` à jour (V3.1, phase 6, compteurs vérifiés).
- [x] Aucune donnée sensible / clé API / token ; `prompt.txt` et `.venv_install_v3.log` déplacés dans `_a_supprimer/` (exclus du dépôt).

## Fichiers à inclure dans le dépôt

| Catégorie | Fichiers / dossiers |
|---|---|
| Documentation | `README.md`, `TUTORIAL.md`, `docs/note_cadrage.md`, `docs/rapport.md`, `docs/soutenance.md`, `docs/checklist_github.md`, `docs/modele_carte.md`, `docs/rapport_*.md` (V3) ; `docs/archive/` (V1/V2 obsolètes, bannière) |
| Données structurées | `data/processed/voitures_propres.csv`, `data/reference/villes_maroc.csv` (lots bruts `data/raw/` non versionnés, re-collectables) |
| Scripts | `scripts/run_all.py`, `scripts/sync_app_copies.py`, `scripts/common.py`, `scripts/scraping/scrape_avito.py`, `scripts/preprocessing/{prepare_data,analyse_prix_manquants,build_dataset_summary,build_api_aggregates}.py`, `scripts/geospatial/{build_city_reference,simplify_geojson}.py`, `scripts/modeling/{train_models,evaluate_v3}.py`, `scripts/testing/cdp_visual_test.py`, `scripts/reporting/build_presentation_v3.py` |
| Modèle | `models/best_model.joblib`, `model_metadata.json`, `metrics.csv`, `holdout_metrics.csv`, `feature_importance.csv`, `shap_importance.csv`, `v3_evaluation.json`, `segment_metrics.csv`, `residual_quantiles.json`, `holdout_predictions.csv`, `api_regions_stats.json` |
| Application | `app/app.py`, `app/app.css`, `app/core/`, `app/views/`, `app/vendor/leaflet/`, `app/maroc_regions.geojson` (0,14 Mo), `app/data/`, `app/models/`, `app/reports/` |
| API | `api/main.py` (4.0.0 : `/health`, `/predict`, `/regions`) |
| Figures / évaluation | `reports/*.png`, `reports/preparation_rapport.json`, `reports/analyse_prix_manquants.json`, `reports/geocodage_villes.json`, `reports/visual/` |
| Présentation | `Presentation_Estimation_Prix_V3.pptx` (à régénérer avec les chiffres V4 avant soutenance) |
| Config / Docker | `config.yaml`, `.streamlit/config.toml`, `Dockerfile.api`, `Dockerfile.app`, `docker-compose.yml` |
| Suivi | `state.json`, `PROGRESS.md` |

## Vérifications techniques (passe du 25/12/2026)

- [x] `scrape_avito.py` paramétré par `config.yaml` (UA honnête, `scrape.log`, 3 tentatives + backoff, `datetime` UTC, dédup par lot) ; tests sur fixtures HTML (`tests/test_scraper.py`).
- [x] `prepare_data.py` régénère le CSV : 36 258 lignes, 18 colonnes, 0 téléphone, rapport de pertes généré (`reports/preparation_rapport.json`).
- [x] `build_city_reference.py` : référentiel de **140 villes**, **99,4 %** des annonces géocodées.
- [x] `train_models.py` ré-entraîne (split groupé, cible log1p + L1, gate `min_r2_cv`/`min_r2_holdout`, SHAP ok) — hold-out MAE 43 308, R² 0,286, R² log 0,630 ; copie `app/models/` synchrone.
- [x] `evaluate_v3.py` rejoue le hold-out à l'identique (garde-fou MAE/R²) et produit intervalle 80 % conditionnel par bande (couverture 81,1 %), 72 segments, prédictions, copie `app/`.
- [x] `streamlit run app/app.py` : AppTest des 7 pages + parcours d'estimation, sans exception.
- [ ] `cdp_visual_test.py` : script mis à jour (check `aucune_erreur_console` hors favicon, URLs des erreurs conservées) — **non rejoué** dans cette passe (Chromium non relancé) ; dernière exécution V3.0 : 11/11.
- [x] Modèle charge et prédit (pytest + API `/predict` avec intervalle + `/regions` + 422/404 vérifiés).
- [x] `pytest -q` : **115 passed** (dont parité app/API, âges 0/négatifs, marques préfixées, immutabilité des cartes, export JSON, synchronisation des copies app/, scraper).
- [ ] `docker compose config` valide ; **build/up non exécuté** (démon Docker arrêté sur cette machine).

## Livrables communiqués

- [ ] Lien URL du dépôt GitHub transmis (après push).
- [ ] URL de l'application déployée (Streamlit Cloud) reportée dans le README.
- [x] Rapport Markdown (`docs/rapport.md`, chiffres V3.1 alignés sur les artefacts).
- [x] Trame de soutenance 15 min (`docs/soutenance.md`, 8 questions pièges) + présentation V3.1 (`Presentation_Estimation_Prix_V3.pptx`).
- [ ] Noms de l'équipe complétés (README, soutenance, diapositive 1).
- [ ] Envoi Teams à `fadil@ehtp.ac.ma` avant le **12/12/2026** (action équipe — échéance du capstone).

## Après le dépôt

- [ ] Vérifier que le lien GitHub est accessible (après push).
- [ ] Confirmer la réception par l'encadrant (après envoi).
- [x] `state.json` à jour avec l'état final V4.0.
- [x] CI GitHub Actions (`.github/workflows/ci.yml`) et `.env.example` / `.editorconfig` fournis.
