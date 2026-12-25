# Journal de progression

## V4.0 — Audit qualité, correctif train/serve, données et durcissement (25/12/2026)

Travail sur copie `Capstone v4` (la V3 reste intacte). Baseline vérifiée : **107 tests passés** ; après modifications : **115 tests passés**.

- **Critique — règle d'inférence unique** : création de `app/core/domain.py` (régions, features dérivées, intervalle 80 %). Correctif du *train/serve skew* : `km_par_an` est `NaN` (imputé par le pipeline) si âge ≤ 0 ou > 100 000 km/an, comme dans `prepare_data.py`. L'API (`api/main.py`) et l'app (`app/core/predict.py`, `app/views/estimation.py`) importent le même module ; test de parité app/API ajouté.
- **Données V4** : `nettoyer_marque` gère les préfixes de listing (`1821 - …`), `Stellantis - …`, `Belle …`, `1ère main …`, emoji et recherche les marques/modèles dans les premiers tokens ; `extraire_modele_norm` se repositionne après la marque. Résultat : marque inconnue **16,6 %** (6 003, contre 22,3 % / 8 094), `modele_norm` 1 336 modalités (6 496 manquants contre 6 883).
- **Modèle V4** : ré-entraînement complet (split groupé 28 998 / 7 260, 0 groupe partagé, CV GroupKFold 5 plis, log1p + L1). CV MAE **45 865** (vs 47 979) ; hold-out **MAE 43 308** (−3,0 %), RMSE 176 513, R² 0,2856, R² log 0,6296 ; MAE médiane 13 052. Réglage retenu : `max_iter=800, lr=0.08, max_depth=None, leaf=20, l2=0`.
- **Évaluation V4** : intervalle 80 % par bande, couverture hold-out **81,1 %** (80,0 / 80,8 / 82,5 / 81,6 / 93,0 %) ; 72 segments ; `models/v3_evaluation.json` version V4.0.
- **API 4.0.0** : `Literal[*REGIONS]`, `bande_prix` dans `/predict`, en-têtes de sécurité, longueurs validées, `km_par_an_max` lu dans `model_metadata.json` ; Docker API copie `core/domain.py`.
- **App** : export JSON de l'estimation (`st.download_button`), SHAP local et intervalle via `core.domain`, cartes sans mutation des entrées (`build_store_map_html`), docstrings/version V4.
- **Outillage** : CI GitHub Actions épinglée par SHA, `.editorconfig`, `.env.example`, `plans/` d'audit-décision.
- **Vérifications** : `pytest -q` → **115 passed** (0 échec, 0 crash pyarrow après ordre d'import pandas/sklearn) ; `sync_app_copies` à jour ; `python scripts/run_all.py --skip-train` non rejoué intégralement (étapes préparation/géo/agrégats/modèle/évaluation exécutées séparément).

## V3.1 — Corrections de l'audit du 17/12/2026 (session WorkBuddy interrompue le 17/12 17:41, reprise et finalisée)

Travail conduit dans le dossier courant (backup complet : `../Capstone v3 - backup 2026-12-17`, 367 fichiers). Suivi ligne à ligne : `audit/SUIVI.md` ; rapport final : `audit/RAPPORT_EXECUTION.md`.

- **Données** : masquage des téléphones dans `prepare_data.py` (151 lignes modifiées, 0 restant) ; rapport de préparation `reports/preparation_rapport.json` ; `km_par_an` → NaN si âge ≤ 0 ou > 100 000 km/an ; Es-Semara → Laâyoune-Sakia El Hamra, Assa → Guelmim-Oued Noun ; `modele_norm` nettoyé (2 608 → 1 263 modalités, familles composées conservées) ; analyse des 11 214 annonces sans prix (`reports/analyse_prix_manquants.json`, MAR documenté).
- **Géocodage** : 140 villes (alias Skhirat, Inzegan, Arfoud, Jrada, Erfoud, Outat El Haj, Laattaouia, Er-Rich, Bejaad, Ksar es-Seghir…), 36 027 / 36 258 lignes (99,4 %) ; GeoJSON allégé 4,30 Mo → 0,14 Mo (`scripts/geospatial/simplify_geojson.py`, original dans `_a_supprimer/`) ; agrégats régionaux décalés sur la carte.
- **Modèle V3.1** : split groupé anti quasi-doublons (28 998 / 7 260, 0 groupe partagé), CV GroupKFold 5 plis, cible `log1p` + perte L1 retenues en CV (MAE CV 47 979 vs 59 914 carré brut), recherche aléatoire (max_iter 800, lr 0,08, depth 6, leaf 20, l2 0). Hold-out : **MAE 44 647 MAD, RMSE 177 140, R² 0,281, R² log 0,625** (baseline 97 016). Gate `min_r2_cv` lu.
- **Évaluation V3.1** : intervalle 80 % conditionnel par bande de prix prédite (résidus out-of-fold du train) → couverture hold-out 80,9 % (80,6 / 80,5 / 80,8 / 83,4 / 97,9 %) ; 71 segments ; métriques par bande dans `v3_evaluation.json` ; `evaluate_v3.py` copie les artefacts dans `app/`.
- **API 3.1.0** : champs validés par `Literal`, `age_vehicule`/`km_par_an` refusés (422), `/regions` sur agrégats précalculés (`models/api_regions_stats.json`, 404 si filtre inconnu), intervalle de la bande prédite, 503 si calibration absente, contrôle de version sklearn, plus de repli ×0,72/×1,28.
- **App** : autonome (artefacts copiés dans `app/` via `scripts/sync_app_copies.py`, test d'égalité), chiffres lus depuis les JSON (`app/core/figures.py`), SHAP local, comparables avec élargissement graduel, `st.iframe`, zoom carte en bas à droite, contraste `--text-muted` #7c8aa0, `.streamlit/config.toml` (barre d'outils réduite), mentions « non localisées ».
- **Scraper** : paramétré par `config.yaml`, UA identifiant le script, `scrape.log`, 3 tentatives + backoff, `datetime` UTC, dédup par lot, `date_annonce` retirée.
- **Docker / dépôt** : `Dockerfile.api` (requirements-api minimal, agrégats + quantiles), `Dockerfile.app` (app autonome), images `3.1`, `requirements-api.txt`, `pytest.ini`, `.dockerignore` ; build Docker non exécuté (démon arrêté).
- **Tests** : **107 passed** (`tests/test_scraper.py`, `test_sync.py` étendu, calibration par bande, API 422/404, téléphones, préparation — 75 → 107) ; CDP complété (check `aucune_erreur_console`) mais non rejoué.
- **Docs** : README, rapport, soutenance (8 questions pièges), model card, checklist, TUTORIAL mis à jour V3.1 ; rapports de phase V3 réécrits ; anciens docs + notebooks déplacés dans `docs/archive/` avec bandeau obsolète ; présentation V3.1 régénérée (8 diapositives).
- **Hors périmètre (à faire par l'équipe)** : GitHub/CI, build Docker, déploiement Streamlit Cloud, noms d'équipe, envoi Teams.


## V3 — Refonte de l'application (routing, design system, Plotly, Leaflet/markercluster, SVG, Manrope) + évaluation enrichie

Travail sur copie de la V2 dans `C:\Users\pc\Desktop\Projets\Data Science\Capstone v3` (la V2 reste intacte). La V3 a été commencée par l'agent freebuff le 17/12/2026 (11:49 → 15:40 UTC, arrêt sur session expirée juste après l'écriture des vues), puis **reprise et finalisée** : vérification de l'app, correction des bugs, tests, API, documentation, présentation.

- **Environnement** : venv V3 (Python 3.13, streamlit 1.61.0, plotly 7.2.0, python-pptx 1.0.2, websockets 16.1.1) ; `requirements.txt` mis à jour (+, −folium qui n'est plus utilisé).
- **Géocodage V3** (`scripts/geospatial/build_city_reference.py`) : référentiel de **126 villes** (lat/lon WGS84), jointure par clé normalisée → **35 788 / 36 258 annonces géocodées (98,7 %)**, 121 villes du jeu couvertes ; les localités sans coordonnées sont agrégées au centroïde de leur région (« Autres localités »). Sorties : `data/reference/villes_maroc.csv`, `app/data/villes_maroc.csv`, `reports/geocodage_villes.json`.
- **Évaluation V3** (`scripts/modeling/evaluate_v3.py`, sans réentraînement, garde-fou split/metrics rejoué) : `models/holdout_predictions.csv` (7 252 lignes), `models/residual_quantiles.json` (P10 −77 352 / P90 +44 599 MAD → intervalle 80 % couvert à **79,98 %** sur le hold-out), `models/segment_metrics.csv` (**63 segments** : région, tranche de prix, énergie, boîte, marque), `models/v3_evaluation.json`.
- **Application V3** : `app/app.py` en `st.navigation` / `st.Page` (7 pages, URL /, /estimation, /carte-regionale, /points-de-vente, /modele, /donnees, /methodologie) ; `app/core/` (data, geo, predict, charts Plotly, maps Leaflet iframe, svg, ui) ; `app/views/` (7 vues) ; `app/app.css` (design system sombre, Manrope + JetBrains Mono, composants, responsive) ; Leaflet 1.9.4 + Leaflet.markercluster 1.5.3 vendorisés dans `app/vendor/leaflet/` ; fond de carte **Esri World Dark Gray Canvas** (tuiles publiques sans clé API).
- **Bugs corrigés à la reprise** :
  - `core/charts.py` `_layout` : `TypeError: dict() got multiple values for keyword argument 'tickfont'` (fusion des overrides d'axes) — corrigé, les 15 graphiques Plotly se construisent.
  - Icônes SVG `table_chart` et `school` utilisées par les vues Données et Méthodologie mais absentes de `core/svg.py` — ajoutées (test dédié : toute icône utilisée existe).
  - Page d'accueil : Streamlit sert la page par défaut à la racine `/` (pas `/accueil`) → toast « Page not found » corrigé (URL `/` dans les tests CDP, texte de la page Méthodologie aligné).
  - Fond de carte CARTO : tuiles filigranées « API KEY REQUIRED » depuis 2026 → remplacé par Esri Dark Gray Base + Reference (polygones, marqueurs et clustering inchangés).
  - Mobile : `initial_sidebar_state="auto"` pour que la barre latérale ne recouvre plus la page sur petit écran.
  - `app/data/dataset_summary.json` absent (l'app retombait sur des compteurs par défaut) → script `scripts/preprocessing/build_dataset_summary.py` ajouté et exécuté (50 023 lignes brutes / 252 lots, 48 416 annonces uniques, 36 258 lignes structurées, 12 régions, 62 marques, prix médian 149 000 MAD, dernière page 1456) ; documenté dans README, TUTORIAL, Méthodologie et checklist.
  - Test CDP `choroplethe_12_regions` parfois KO (iframe Leaflet évaluée avant son rendu) → attente explicite du rendu de la carte (leaflet + polygones/marqueurs) avant lecture, 20 s max.
- **API V3** (`api/main.py`, version 3.0.0) : `GET /health`, `POST /predict` (ajoute `intervalle_80_mad`), `GET /regions` (prix médian / écart national par région, filtre `marque`/`energie`), réutilise `core.geo.region_stats`.
- **Config** : section `app` de `config.yaml` complétée (map_min_effectif, map_faible_effectif, default_year, default_km, cities_file).
- **Tests** : **75 passed** (contre 27 en V2) — nouveaux fichiers `tests/test_geo_v3.py`, `tests/test_predict_v3.py`, `tests/test_charts_maps_v3.py`, `tests/test_app_v3.py` (AppTest des 7 pages + parcours d'estimation + filtres), `tests/test_api.py` étendu (/regions, intervalle), `tests/test_map_regions.py` lit `core.geo.REGION_ALIAS`.
- **Tests visuels/flux Chromium/CDP** (`scripts/testing/cdp_visual_test.py`, headless via Brave/Chrome, WebSocket CDP) : 7 pages OK, **0 exception Streamlit, 0 erreur JS**, design sombre + Manrope + SVG data URI, graphiques Plotly (accueil 3, modèle 5, données 3, carte 1), choroplèthe **12 régions**, points de vente **120 villes / clusters + pins**, parcours estimation **139 564 MAD [62 212 – 184 163]** — **11/11 vérifications OK**. Captures : `reports/visual/*.png`, rapport `reports/visual/cdp_report.json`.
- **Docs & livrables** : `README.md` V3, `docs/rapport.md`, `docs/soutenance.md`, `docs/modele_carte.md`, `docs/checklist_github.md`, `TUTORIAL.md`, `state.json` V3 ; **`Presentation_Estimation_Prix_V3.pptx`** (8 diapositives, générée par `scripts/reporting/build_presentation_v3.py` à partir du modèle V2).

Reste (équipe) : push GitHub, déploiement Streamlit Cloud + URL dans le README, envoi Teams avant le 12/12/2026.

---

# Journal de progression — V2 (13/12/2026)

## V2 — Refonte alignée capstone + cours (ch. 1-6), dossier `projet_fad_ds_V2` (l'original V1 est intact)

Travail sur copie de la V1, améliorations de l'audit du 13/12/2026 appliquées et vérifiées :

- **Protocole d'évaluation (ch. 5)** : split train/test d'abord (29 006/7 252), CV 5 plis et recherche aléatoire (8 tirages) dans le train seul, hold-out scoré une fois. Fini la CV sur 100 % des données avant le split (V1).
- **Résultats V2** : CV train — Baseline MAE 98 932/R² −0,044 ; Ridge 69 872/0,205 ; RandomForest 59 686/0,255 ; **HistGradientBoosting 60 527/0,261** (réglé : max_iter=800, lr=0,08, depth=4). **Hold-out : MAE 59 322 MAD, RMSE 177 959, R² 0,248** (baseline 96 127 MAD). Population différente de la V1 (lignes à marque inconnue conservées + imputées) : comparaison directe des scores V1/V2 non valide.
- **Données** : 36 258 lignes structurées ; marques validées (62 modalités, variantes normalisées, marques composées, repli modèle→marque) contre 1 182 parasites en V1 ; mapping régions complété (**0,5 % de régions manquantes** contre 11,8 %) ; km aberrants → NaN ; `modele_norm` ajoutée (testée : gain CV mesuré) ; `prix_10k`/`*_code` supprimés.
- **Carte** : alias Fès-Meknès corrigé au caractère près (source = GeoJSON) — **12/12 régions alimentées**, garanti par `tests/test_map_regions.py`.
- **Interprétation** : importance par permutation (variables brutes) + SHAP réparé (TreeExplainer + gradient |SHAP|, statut `ok` en métadonnées) ; les figures périmées de la V1 (ère RandomForest) sont remplacées.
- **Reproductibilité (ch. 6)** : `config.yaml` réellement lu (seuils, hyperparamètres, année de référence figée 2026, quality gate) ; `requirements.txt` aligné sur l'environnement réel (sklearn 1.7.2) + fastapi/pytest ; métadonnées JSON versionnées (features, versions, protocole) ; `train_models.py` ne réécrit plus `state.json`.
- **Data product (ch. 6)** : API FastAPI (`GET /health`, `POST /predict`, vérifiée en réel), `Dockerfile.api/.app`, `docker-compose.yml` (`docker compose config` OK ; build non exécuté, démon Docker arrêté) ; app Streamlit : champ puissance fiscale retiré (inutilisé), dépréciations corrigées, inventaire dynamique.
- **Tests** : **27 passés** (données, unités de préparation, gate hold-out rejoué à l'identique, carte, API). Notebooks 01–04 ré-exécutés et livrés avec sorties ; présentation V2 régénérée (`Presentation_Estimation_Prix_V2.pptx`, 8 diapositives, chiffres alignés).
- **Docs** : `rapport.md` réécrit sur les chiffres V2, model card alignée, bannières V2 sur les rapports de phase (chiffres intermédiaires tracés comme historique), checklist GitHub honnête (14/21 fait ; reste le push/Cloud/Teams, actions équipe).
- **Variables du capstone non retenues** (puissance fiscale, état) : décision documentée (liste capstone indicative ; champs non structurés dans la source).

Reste (équipe) : push GitHub, déploiement Streamlit Cloud + URLs dans le README, envoi Teams avant le 12/12/2026.

---

# Journal de progression — Projet Data Science / SIG (EHTP — PR. FADIL)

## Méthodologie
Le projet suit désormais la méthodologie du cours dsFadel_cours (6 chapitres, Pr. Abdelhamid Fadel) : CRISP-DM, rapports de collecte/description/exploration/qualité, nettoyage documenté, inventaire des variables, feature log, modèle baseline + comparaison, analyse des résidus, model card, application Streamlit, config.yaml (pas de constantes en dur), requirements.txt (versions épinglées), tests pytest.

---

## Checkpoints

### 2026-12-10 10:03 — Initialisation
- Lu `prompt.txt` (cahier des charges). Créé l'arborescence.
- Créé `state.json` et `PROGRESS.md`.

### 2026-12-10 10:10 — Phase 1 : Compréhension du métier
- `docs/note_cadrage.md` rédigé.

### 2026-12-10 10:15 — Phase 2 : Collecte (en cours, arrière-plan, PID 12636)
- `scripts/scraping/scrape_avito.py` : extraction JSON `__NEXT_DATA__`, idempotent, pas de données synthétiques.
- `scripts/scraping/watch_collecte.sh` lancé (PID 1896) : vérifie toutes les 5 min, log dans `data/raw/watch_collecte.log`, s'arrête à 50 000 annonces ou quand le scraper s'arrête.
- État à 11:27 : **page 976, ~34 393 annonces, 172 lots**. Objectif 50 000–100 000.
- Erreur `TypeError: Object of type function is not JSON serializable` corrigée (`default=str` sur les deux `json.dump`). Vérifié sans erreur.

### 2026-12-10 10:19 — Phase 3 : Préparation
- `scripts/preprocessing/prepare_data.py` : dédoublement, filtre prix, nettoyage marque, **filtrage plages métier** (prix [5k ; 5M], année [1990 ; 2027], km ≥ 0), enrichissement ville→région, feature engineering.
- **22 793 lignes structurées** (`data/processed/voitures_propres.csv`), prix min 5 000 / max 4 600 000 MAD.

### 2026-12-10 10:25 / 11:28 — Phases 4-5 : Modélisation & évaluation (conforme cours)
- `scripts/modeling/train_models.py` : **DummyRegressor (baseline médiane)** + Ridge + Random Forest + HistGradientBoosting, CV 5 plis, **analyse des résidus**, SHAP, figures.
- Sur 22 793 lignes : **RandomForest** — R2 CV=0,292, R2 hold-out=0,306, MAE=62 686 MAD.
- Erreurs en unité cible (MAD) à côté du baseline. Figure résidus + pred_vs_reel générées.
- Aucune erreur JSON. Tests pytest : **11 passés** (qualité données + chargement/prediction/baseline modèle).

### 2026-12-10 10:32 — Phase 6 : Déploiement
- `app/app.py` : Streamlit, 3 onglets (estimation, carte choroplèthe, aperçu données).
- Géojson 12 régions du Maroc. Données + modèle recopiés dans `app/`.
- Application vérifiée : `http://localhost:8501`, HTTP 200.

### Documentation (conforme cours)
- `docs/rapport_collecte.md` (chap. 2)
- `docs/rapport_description.md` (chap. 3)
- `docs/rapport_exploration.md` (chap. 3)
- `docs/rapport_qualite.md` (chap. 3)
- `docs/rapport_nettoyage.md` (chap. 4)
- `docs/inventaire_variables.md` (chap. 4)
- `docs/log_features.md` (chap. 4)
- `docs/modele_carte.md` (chaps. 5-6)
- `docs/rapport.md` (synthèse 6 phases CRISP-DM)
- `docs/soutenance.md` (trame 15 min)
- `docs/checklist_github.md`
- `config.yaml`, `requirements.txt`, `tests/` (pytest)

---

## Prochaines actions (suite)
1. **Surveillance automatique active** : le watcher (PID 1896) vérifie toutes les 5 min jusqu'à 50 000 annonces ou arrêt du scraper.
2. À la fin de la collecte (50k-100k) : relancer `prepare_data.py` puis `train_models.py` sur le jeu complet.
3. Recopier modèle + données dans `app/`, re-vérifier l'app (HTTP 200).
4. **Dépôt Teams `fadil@ehtp.ac.ma` avant le 12/12/2026** (étape à votre charge, laissée de côté comme demandé).
### 2026-12-10 — Validation et corrections de fin de session
### 2026-12-10 — Validation complète de la chaîne (fin de session)

- `scripts/preprocessing/prepare_data.py` ré-exécuté : **28 259 lignes structurées**, prix [5 000 ; 4 600 000] MAD, 12 régions + NaN.
- `scripts/modeling/train_models.py` ré-exécuté : 4 modèles comparés (Dummy + Ridge + RandomForest + HistGradientBoosting), CV 5 plis. **Meilleur : HistGradientBoosting — R² CV 0,276, MAE 60 781 MAD ; Hold-out MAE 58 382 / R² 0,270.** SHAP, résidus, figures générés.
- Modèle + données copiés dans `app/` (déploiement Phase 6).
- Bug Folium corrigé : `formatter=tooltip_fn` → infobulle statique `fields=["tooltip"]`. Rendu carte vérifié sans erreur JSON.
- `.gitignore` ajouté (Python, `__pycache__`, `.pytest_cache`, `.env`, `*.log`).
- **4 notebooks `.ipynb` créés dans `notebooks/`** (méthodologie cours Pr. Fadel) : 01_collecte, 02_preparation, 03_modelisation_evaluation, 04_deploiement_streamlit. Tous exécutés sans erreur via nbclient.
- Tests pytest : **11/11 passés**.
- `state.json` : compteurs à jour (39 643 brutes, 28 259 structurées, meilleur modèle HistGradientBoosting), écart 39 643/50 000 = **79,29 % (non atteint à 100 %, cause réseau Avito journalisée)**.
- `docs/rapport.md` : mis à jour avec les scores et volumétrie réelles.

**Condition volumétrique 39 643 / 50 000 : 79,29 % — NON ATTEINTE à 100 %.** Écart 10 357 annonces. Cause réelle : timeouts HTTPS, `RemoteDisconnected`, `NameResolutionError www.avito.ma` (voir `data/raw/scrape.log`). Aucune donnée synthétique fabriquée.

- `app/app.py` : corrigé le bug Folium `TypeError: Object of type function is not JSON serializable` (`formatter=tooltip_fn` remplacé par une infobulle statique `fields=["tooltip"]` ; propriétés enrichies en amont en Python). Rendu carte vérifié hors Streamlit sans erreur.
- `.gitignore` : ajouté (Python, `__pycache__`, `.pytest_cache`, `.env`, `*.log`) pour le dépôt GitHub.
- `state.json` : compteurs mis à jour d'après `_checkpoint.json` (39 643 annonces, 1 159 pages, 199 lots), écart 10 357 vs objectif 50 000 min, cause réelle journalisée (timeouts / RemoteDisconnected / NameResolutionError sur Avito), `next_action` révisé.
- `docs/rapport.md` : cohérence avec les artefacts réels (22 793 lignes structurées, RandomForest retenu R² CV 0,292 / hold-out 0,306, MAE 62 686 MAD, volumétrie et écart de collecte réels).
- Vérification : `state.json` valide, tous les scripts Python compilent, rendu Folium OK, tests pytest **11/11 passés**.
### 2026-12-10 — Objectif collecte atteint et chaine complete validee

- `scripts/scraping/scrape_avito.py` : **50 003 annonces collectées sur 1 455 pages / 251 lots** — objectif 50 000 atteint a 100,01 %, arret automatique du scraper. Aucune donnee synthetique.
- `scripts/preprocessing/prepare_data.py` : **36 129 lignes structurees**, prix [5 000 ; 5 000 000] MAD, 12 regions + NaN. Tests qualite OK.
- `scripts/modeling/train_models.py` : 4 modeles compares (Dummy + Ridge + RandomForest + HistGradientBoosting), CV 5 plis. **Meilleur : HistGradientBoosting — R² CV 0,271, MAE 62 156 ; Hold-out MAE 63 210 / R² 0,231.** SHAP, residus, figures generees.
- `app/app.py` : donnees et modele recopies dans `app/`. Bug Folium corrige (infobulle statique). Carte choroplèthe verifiee.
- `notebooks/` : 4 notebooks `.ipynb` crees et executes sans erreur (01_collecte, 02_preparation, 03_modelisation_evaluation, 04_deploiement_streamlit).
- Tests pytest : **11/11 passes**.
- `state.json` : compteurs finals (50 003 brutes, 36 129 structurees, 251 lots, 1 455 pages, HistGradientBoosting, ecart 0, objectif 100,01 %).
- `docs/rapport.md` : mis a jour avec les scores et volumétrie reelles.
- `.gitignore` : ajoute.

**Condition volumétrique 50 003 / 50 000 : 100,01 % — ATTEINTE.**

**Reste a faire : Depot Teams `fadil@ehtp.ac.ma` avant le 12/12/2026 (echeance ce jour).**

---
### 2026-12-11 — Re-collecte + Re-entraînement complet (objectif ≥ 50 005)
- `scripts/scraping/scrape_avito.py --max 50005` : **+35 annonces** (page 1456), total **50 023 sur disque** (50 038 checkpoint), **252 lots**. Objectif ≥ 50 005 **ATTEINT (100,05 %)**.
- `scripts/preprocessing/prepare_data.py` : **36 130 lignes structurées** (nettoyées, dédoublonnées, enrichies), prix [5 000 ; 5 000 000] MAD, 12 régions. Fix bug `MOTS_NON_MARQUE`.
- `scripts/modeling/train_models.py` : 4 modèles, CV 5 plis. **Meilleur : HistGradientBoosting — R² CV 0,289, MAE 59 383 ; Hold-out MAE 61 259 / R² 0,244.** (Amélioration vs 0,271/63 210/0,231).
- Modèle + données recopiés dans `app/` (best_model.joblib, model_metadata.joblib, voitures_propres.csv).
- Tests pytest : **11/11 passés**.
- `state.json` : compteurs mis à jour (50 023 brutes, 36 130 structurées, 252 lots, page 1456, HGB R² CV 0,289).
- Application Streamlit redémarrée et vérifiée : `http://localhost:8501` (HTTP 200), 3 onglets fonctionnels.

---
### 2026-12-25 — V4.0 : lanceur `.bat` réparé et vérifié
- `lancer.bat` : création automatique de `.venv` si absent (fallback `py -3.13` puis `python`), installation des dépendances si `streamlit.exe` manque, puis lancement Streamlit sur le port 8501.
- `.venv` V4 : copié depuis le `.venv` V3 validé (versions épinglées, sans accès réseau).
- Vérification : `cmd /c lancer.bat` démarre l'application, `http://localhost:8501/_stcore/health` répond HTTP 200, page d'accueil HTTP 200.
- Tests : `pytest` → **115 passed**.
