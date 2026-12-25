# Tutoriel — Lancement & utilisation (V4.0)

> Le guide complet (installation, déploiement, structure) est dans le **[README.md](README.md)**.
> Ce fichier ne rappelle que les commandes essentielles, vérifiées le 25/12/2026 (V4.0).

## Installation

```bash
cd "C:/Users/pc/Desktop/Projets/Data Science/Capstone v4"
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Lancer le projet

```bash
# Application Streamlit V4 (recommandé pour la démo)
streamlit run app/app.py                       # http://localhost:8501
# Pages : / (Accueil) · /estimation · /carte-regionale · /points-de-vente · /modele · /donnees · /methodologie

# API seule
uvicorn api.main:app --port 8000               # http://localhost:8000/docs

# Docker (API + Streamlit)
docker compose up --build                      # Streamlit :8501, API :8000
```

## Rejouer le pipeline

```bash
# Tout d'un coup (préparation → géo → modèle → évaluation → synchronisation app/ → pytest)
python scripts/run_all.py

# Ou étape par étape :
python scripts/scraping/scrape_avito.py --max 50005   # reprise auto via checkpoint (réseau)
python scripts/preprocessing/prepare_data.py          # 36 258 lignes + reports/preparation_rapport.json
python scripts/geospatial/build_city_reference.py     # 140 villes → data/reference/ + app/data/
python scripts/geospatial/simplify_geojson.py         # GeoJSON allégé (0,14 Mo)
python scripts/preprocessing/analyse_prix_manquants.py # rapport B1
python scripts/preprocessing/build_dataset_summary.py # app/data/dataset_summary.json
python scripts/preprocessing/build_api_aggregates.py  # models/api_regions_stats.json
python scripts/modeling/train_models.py               # CV groupée + recherche + hold-out unique + SHAP
python scripts/modeling/evaluate_v3.py                # calibration par bande, segments, prédictions, copie app/
python scripts/sync_app_copies.py                     # synchronise toutes les copies app/
pytest -q                                             # 115 tests
```

## Tests visuels / flux (Chromium/CDP)

Serveur Streamlit lancé sur le port 8501, puis dans un autre terminal (Chromium requis) :

```bash
python scripts/testing/cdp_visual_test.py --base-url http://127.0.0.1:8501
# -> 7 pages, 0 exception, 0 erreur JS, check « aucune_erreur_console » (hors favicon) ; captures écrites dans reports/visual/
```

## Exemples API

```bash
curl -X POST http://localhost:8000/predict -H "Content-Type: application/json" -d "{\"annee\":2020,\"kilometrage\":60000,\"marque\":\"Dacia\",\"modele_norm\":\"Sandero\",\"energie\":\"Diesel\",\"boite_vitesses\":\"Manuelle\",\"region\":\"Casablanca-Settat\"}"
# -> {"prix_mad_estime": 129703.82, "intervalle_80_mad": {"bas_mad": 105916.53, "haut_mad": 162646.61}, "bande_prix": "100–200k MAD", ...}

curl http://localhost:8000/regions                 # prix médian / écart national par région (12 régions)
curl "http://localhost:8000/regions?marque=Dacia"  # même filtre que la carte de l'app
# valeur inconnue -> 422 (energie/boite/region) ; filtre inconnu -> 404 ; champ age_vehicule -> 422
```

## Résultats V4.0 (référence)

Hold-out scellé (7 260 annonces, split groupé) : **MAE 43 308 MAD, RMSE 176 513 MAD, R² 0,286, R² log 0,630** (baseline : MAE 97 016 MAD).
CV GroupKFold 5 plis (train) : HistGradientBoosting (L1, log1p) MAE 45 865 MAD / R² 0,250.
Intervalle 80 % conditionnel par bande de prix prédite : couverture hold-out **81,1 %** (80,0 / 80,8 / 82,5 / 81,6 / 93,0 % par bande) · 72 segments évalués.
Géocodage : 140 villes, **99,4 %** des annonces localisées. Marque inconnue : **16,6 %** (contre 22,3 % en V3.1).

## Présentation

```bash
python scripts/reporting/build_presentation_v3.py   # régénère Presentation_Estimation_Prix_V3.pptx (8 diapositives)
```
