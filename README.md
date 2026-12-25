# Plateforme d'estimation des prix des voitures d'occasion — V4.0

Projet Data Science / SIG — EHTP, 2ᵉ année GIS Sujet n°1 du Capstone Project Data-Science GIS v2026.
Réalisé par : 
  **Équipe :** Ahmed Riyad Salghi, Elardi Hind, El ghabri Hassnae

Prédiction du prix des voitures d'occasion au Maroc (MAD) à partir des annonces Avito scrapées, avec carte choroplèthe régionale et carte des points de vente. Démarche CRISP-DM en 6 phases, méthodologie des chapitres 1 à 6 du cours `dsFadel_cours`.

**Application (lien à compléter après déploiement) :** `https://[votre-app].streamlit.app` — voir [Déploiement](#déploiement).

**Rapport académique (PDF) :** [docs/Rapport_Plateforme_estimation_prix_voitures_occasion.pdf](docs/Rapport_Plateforme_estimation_prix_voitures_occasion.pdf)

> Équipe : **Ahmed Riyad Salghi, Elardi Hind, El Ghabri Hassnae**. Dépôt : https://github.com/AmedoGIS/capstone-prix-voitures-occasion — lien transmis via Teams à `fadil@ehtp.ac.ma` avant le 12/12/2026 (consigne du capstone).

## Nouveautés V4.0 (25/12/2026, audit qualité et amélioration continue)

- **Règle d'inférence unique API/app** : `app/core/domain.py` centralise les features dérivées et l'intervalle 80 %. Correctif critique de *train/serve skew* : `km_par_an` vaut `NaN` (imputé par le pipeline) si l'âge est ≤ 0 ou si le ratio dépasse `km_par_an_max`, exactement comme dans `prepare_data.py`. L'API et l'app ne peuvent plus diverger.
- **Modèle V4.0** : même protocole strict (split groupé anti quasi-doublons 28 998 / 7 260, CV GroupKFold 5 plis, cible `log1p` + perte L1, hold-out scellé). Hold-out : **MAE 43 308 MAD** (−3,0 % vs V3.1), RMSE 176 513 MAD, R² 0,2856, R² log 0,6296 (baseline MAE 97 016 MAD). MAE CV groupée : **45 865 MAD** (−4,4 % vs V3.1).
- **Données** : extraction marque/modèle renforcée (identifiants de listing « 1821 - … », « Stellantis - … », « 1ère main … », emoji, tournures) → marque inconnue **16,6 %** contre 22,3 % en V3.1, `modele_norm` 1 336 modalités (6 496 manquants contre 6 883).
- **API 4.0.0** : version dynamique des régions (`Literal[*REGIONS]`), `bande_prix` dans la réponse `/predict`, en-têtes de sécurité (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`), validation de longueur des champs, `km_par_an_max` lu dans les métadonnées du modèle.
- **Application** : export JSON d'une estimation (`Télécharger cette estimation`), SHAP local et intervalle alimentés par le domaine partagé, cartes sans mutation des données d'entrée.
- **Qualité & outillage** : **115 tests pytest** (dont parité app/API, âges 0/négatifs, récupération des marques préfixées, immutabilité des cartes, export), workflow GitHub Actions épinglé par SHA, `.editorconfig`, `.env.example`, `plans/` d'audit.
- **Docker** : images `4.0`, `Dockerfile.api` copie le module de domaine pur `app/core/domain.py` (aucune dépendance Streamlit).

## Résultats (V4.0, vérifiés le 25/12/2026)

| Modèle (CV GroupKFold 5 plis, train seul) | MAE CV (train) | RMSE CV | R² CV |
|---|---:|---:|---:|
| Baseline (médiane) | 98 708 MAD | 219 369 MAD | −0,043 |
| Ridge | 67 752 MAD | 191 087 MAD | 0,209 |
| RandomForest | 57 481 MAD | 184 056 MAD | 0,265 |
| HistGradientBoosting (carré, brut) | 58 798 MAD | 184 139 MAD | 0,265 |
| HistGradientBoosting (carré, log1p) | 48 314 MAD | 185 390 MAD | 0,256 |
| HistGradientBoosting (L1, brut) | 46 042 MAD | 186 247 MAD | 0,249 |
| **HistGradientBoosting (L1, log1p)** | **45 865 MAD** | **186 073 MAD** | **0,250** |

Hold-out scellé (7 260 lignes, scoré une seule fois) : **MAE 43 308 MAD, RMSE 176 513 MAD, R² 0,2856, R² log 0,6296** (baseline sur le même hold-out : MAE 97 016 MAD, R² −0,043). Réglage retenu : `max_iter=800, learning_rate=0.08, max_depth=None, min_samples_leaf=20, l2=0.0`.

Intervalle 80 % conditionnel par bande de prix prédite : offsets (< 100 k : −17 724/+25 240 ; 100–200 k : −23 787/+32 943 ; 200–350 k : −51 722/+83 617 ; 350–600 k : −100 800/+186 844 ; > 600 k : −175 426/+482 334 MAD), couverture hold-out **81,1 %** globale (80,0 / 80,8 / 82,5 / 81,6 / 93,0 % par bande). Détail : `models/metrics.csv`, `models/holdout_metrics.csv`, `models/v3_evaluation.json`, `models/residual_quantiles.json`, `models/model_metadata.json`.

## Données

- **Collecte réelle** (aucune donnée synthétique) : scraping Avito (`scripts/scraping/scrape_avito.py`, JSON `__NEXT_DATA__`, lots de 200 + checkpoint, dédoublonnage par lot, `scrape.log`, 3 tentatives avec backoff, User-Agent identifiant le script).
- Lots bruts : **50 023 lignes** (252 fichiers `data/raw/lot_*.csv`) dont **48 416 annonces uniques** ; 11 214 sans prix analysées (`reports/analyse_prix_manquants.json`).
- Jeu structuré : **36 258 lignes × 18 colonnes** après dédoublonnage, filtre prix renseigné, plages métier et masquage des téléphones (`data/processed/voitures_propres.csv`). Rapport de pertes : `reports/preparation_rapport.json`.
- Référentiel géographique : `data/reference/villes_maroc.csv` (140 villes, source versionnée ; copie `app/data/villes_maroc.csv`).
- Cible : `prix_mad` (MAD). Features : `annee`, `kilometrage`, `age_vehicule`, `km_par_an`, `marque`, `modele_norm`, `energie`, `boite_vitesses`, `region` (ville → région, 12 régions).
- Variables du sujet capstone **non retenues** (choix documenté dans `docs/note_cadrage.md`) : puissance fiscale et état — non extraites fiablement, aucun champ structuré correspondant dans la source.

## Installation & lancement

Prérequis : Python 3.13.

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows (source .venv/bin/activate sous Linux/macOS)
pip install -r requirements.txt

# Pipeline complet (préparation → géo → modèle → évaluation → tests)
python scripts/run_all.py

# Application Streamlit V4 (modèle local embarqué)
streamlit run app/app.py        # http://localhost:8501 (7 pages)

# — ou — API FastAPI seule
uvicorn api.main:app --port 8000   # /health + /predict + /regions + /docs

# — ou — les deux via Docker (API :8000 + Streamlit :8501)
docker compose up --build
```

Rejouer le pipeline étape par étape (équivalent de `run_all.py`) :

```bash
python scripts/scraping/scrape_avito.py --max 50005            # collecte (réseau, option --with-scrape)
python scripts/preprocessing/prepare_data.py                   # → data/processed/voitures_propres.csv + reports/preparation_rapport.json
python scripts/geospatial/build_city_reference.py              # → data/reference/villes_maroc.csv + app/data/
python scripts/geospatial/simplify_geojson.py                  # → app/maroc_regions.geojson allégé (idempotent)
python scripts/preprocessing/analyse_prix_manquants.py         # → reports/analyse_prix_manquants.json
python scripts/preprocessing/build_dataset_summary.py          # → app/data/dataset_summary.json
python scripts/preprocessing/build_api_aggregates.py           # → models/api_regions_stats.json
python scripts/modeling/train_models.py                        # → models/ + reports/ + copie app/models/
python scripts/modeling/evaluate_v3.py                         # → quantiles, segments, v3_evaluation.json + copie app/
python scripts/sync_app_copies.py                              # → synchronise toutes les copies app/
pytest -q                                                      # 115 tests
streamlit run app/app.py --server.port 8501 &                  # puis :
python scripts/testing/cdp_visual_test.py --base-url http://127.0.0.1:8501   # tests visuels/flux Chromium/CDP
python scripts/reporting/build_presentation_v3.py              # régénère Presentation_Estimation_Prix_V3.pptx
```

Toute la configuration (chemins, seuils, hyperparamètres, quality gate, réglages d'affichage) est dans **`config.yaml`** ; les chiffres affichés dans l'app viennent des JSON (`app/data/dataset_summary.json`, `app/models/*.json`) via `app/core/figures.py` ; aucun secret dans le dépôt. Les variables optionnelles sont documentées dans `.env.example`.

## Déploiement

- **Local / Docker** : voir ci-dessus (`docker-compose.yml`, `Dockerfile.api` et `Dockerfile.app` images `4.0` ; `docker compose config` validé ; build non exécuté sur cette machine, démon Docker arrêté).
- **Streamlit Community Cloud** : pousser ce dépôt sur GitHub, puis *New app* → repo → **Main file path : `app/app.py`** → l'app est autonome (`app/data/`, `app/models/`, `app/reports/`, `app/vendor/leaflet/`, `app/maroc_regions.geojson` embarqués). Reporter ensuite l'URL obtenue en tête de ce README.
- **API seule** : `uvicorn api.main:app` sur tout hébergeur Python (variable éventuelle `API_URL` pour brancher l'app Streamlit sur l'API déployée).
- **CI** : `.github/workflows/ci.yml` installe les dépendances épinglées et lance `python -m pytest -q` à chaque push/PR (Actions épinglées par SHA).

## Structure

```
app/            application Streamlit V4 (autonome : données, modèle, métriques, GeoJSON, Leaflet embarqués)
  app.py        point d'entrée (st.navigation / st.Page, 7 pages)
  app.css       design system (Manrope, palette télémétrie, composants, responsive)
  core/         domain · data · geo · predict · charts (Plotly) · maps (Leaflet iframe) · svg · ui · figures
  views/        accueil · estimation · carte_regionale · carte_interactive · modele · donnees · methodologie
  data/ models/ reports/   copies synchronisées des artefacts (scripts/sync_app_copies.py)
  vendor/       leaflet 1.9.4 + leaflet.markercluster 1.5.3 (fichiers locaux)
api/            API FastAPI V4.0 (/health, /predict, /regions)
scripts/        scraping/ · preprocessing/ · geospatial/ · modeling/ · testing/ (CDP) · reporting/ · common.py · sync_app_copies.py · run_all.py
data/raw/       lots bruts (jamais édités à la main) · data/processed/ jeu structuré · data/reference/ villes
models/         best_model.joblib + metrics/holdout/feature_importance + v3_evaluation.json + segment_metrics.csv
                + residual_quantiles.json + holdout_predictions.csv + model_metadata.json + api_regions_stats.json
reports/        figures (permutation, SHAP, prédiction vs réel, résidus) · preparation_rapport.json · analyse_prix_manquants.json · geocodage_villes.json · visual/
tests/          pytest : données, préparation, scraper, modèle, domaine partagé, carte, géo, estimation, graphiques, API, sync, app
docs/           rapport complet, cadrage, rapports de phase, model card, soutenance, checklist, archive V1/V2
config.yaml · requirements.txt · requirements-api.txt · Dockerfile.api/.app · docker-compose.yml · .github/workflows/ci.yml
```

## Documentation

- Rapport complet : [`docs/rapport.md`](docs/rapport.md)
- Note de cadrage : [`docs/note_cadrage.md`](docs/note_cadrage.md)
- Model card : [`docs/modele_carte.md`](docs/modele_carte.md)
- Soutenance 15 min : [`docs/soutenance.md`](docs/soutenance.md) · Checklist dépôt : [`docs/checklist_github.md`](docs/checklist_github.md)
- Tutoriel express : [`TUTORIAL.md`](TUTORIAL.md) · Journal de bord : `PROGRESS.md` (V4.0 en tête) · État : `state.json`
- Rapports de phase (collecte, description, exploration, qualité, nettoyage, variables, features) : `docs/rapport_*.md` ; versions V1/V2 dans `docs/archive/`.

## Limites

Prix **affiché** Avito ≠ prix de transaction ; couverture géographique inégale (Casablanca-Settat 36,2 %) ; `marque` inconnue pour 16,6 % des annonces (catégorie « Inconnu ») ; bande > 600 k MAD peu peuplée en hold-out (43 prédictions, intervalle conservateur) ; modèle indicatif, non utilisable comme cotation officielle. Détail dans le rapport (§5-6).
