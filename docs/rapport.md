# Rapport — Plateforme d'estimation des prix des voitures d'occasion (Maroc)

**Cadre :** Capstone Project Data Science / SIG — EHTP, 2ᵉ année GIS, Pr. Abdelhamid Fadil — Sujet n°1
**Cible :** prix du véhicule en MAD (`prix_mad`) · **Démarche :** CRISP-DM (6 phases), chapitres 1–6 du cours
**Version :** V4.0 (25/12/2026) — hérite des correctifs V3.1 et ajoute : règle d'inférence unique API/app (`app/core/domain.py`), correctif `km_par_an` (âge ≤ 0 / seuil), extraction marque/modèle renforcée, API 4.0.0 durcie, export JSON, CI GitHub Actions, 115 tests
**Dépôt :** GitHub + lien application dans le README ; envoi Teams `fadil@ehtp.ac.ma` avant le 12/12/2026 (hors périmètre de cette passe locale)

---

## 1. Compréhension du métier (Phase 1)

**Problématique.** Le marché marocain de la voiture d'occasion est vaste et opaque : aucune cotation publique de référence. Objectif : estimer automatiquement le prix affiché d'un véhicule à partir de ses caractéristiques et de sa localisation, et visualiser les prix médians par région.

**Cas d'usage.** (1) Estimation instantanée via formulaire web ; (2) carte choroplèthe du prix médian par région (12 régions) ; (3) carte des points de vente ; (4) aide à la décision acheteur/vendeur — à titre indicatif uniquement.

**Variables.** La liste du sujet capstone est indicative (« les variables citées sont juste à titre indicatif ») : l'équipe définit les variables utilisées. Retenues (source Avito) : marque, modèle, année, kilométrage, énergie, boîte de vitesses, ville → région enrichie. **Non retenues, avec justification :** puissance fiscale et état — absents des champs structurés Avito exploités, présents seulement en texte libre non fiabilisé dans le titre ; les extraire aurait produit une variable majoritairement manquante/bruitée (décision tracée dans `docs/note_cadrage.md` §4 et `docs/log_features.md`).

**Contraintes.** Données réelles uniquement (aucune synthétique) ; prix affiché ≠ prix de transaction ; biais d'annonces ; collecte soumise à disponibilité réseau/anti-bot.

## 2. Compréhension des données (Phase 2)

**Source.** Pages de listing Avito Maroc ; extraction du JSON embarqué `__NEXT_DATA__` (~35–38 annonces/page). Script idempotent : reprise par checkpoint (`data/raw/_checkpoint.json`, page 1456), sauvegarde par lots de 200, dédoublonnage par `id_annonce` avant écriture de chaque lot, journal par page (`data/raw/scrape.log`), 3 tentatives avec backoff, User-Agent identifiant le script (`config.yaml` → section `scraping`). Détail : `docs/rapport_collecte.md`.

**Volumétrie (comptée, pas déclarée).**
- Lignes brutes dans les lots : **50 023** (252 lots) — le seuil « 50 000 annonces » du sujet capstone est atteint en lignes collectées.
- `id_annonce` uniques : **48 416** (1 607 lignes sont des re-collectes du même identifiant) — en annonces uniques, l'objectif n'est pas atteint ; l'écart est ici explicite plutôt que maquillé.
- Sans prix : **11 214 annonces uniques (23,2 %)**. Analyse (`scripts/preprocessing/analyse_prix_manquants.py` → `reports/analyse_prix_manquants.json`) : les annonces sans prix ont les mêmes taux de renseignement année/km/ville que celles avec prix ; les parts sans prix varient selon la ville (Rabat 32,6 %, Agadir 29,0 %, Casablanca 22,5 %, Tanger 22,3 %) → hypothèse d'un manque plutôt lié à la ville/au vendeur qu'aléatoire (MAR, non MNAR sur les caractéristiques observées). Non imputable pour la cible : exclues et comptées.
- Structurées après préparation : **36 258 lignes × 18 colonnes** (voir §3).

**Qualité observée (jeu structuré V4).** `prix_mad` complet par construction (filtre) ; prix ∈ [5 000 ; 5 000 000] MAD (médiane 149 000) ; année ∈ [1990 ; 2026] ; `marque` manquante **16,6 %** (6 003 lignes — contre 8 094 en V3.1, catégorie « Inconnu » au pipeline) ; `region` manquante **191 lignes (0,53 %)** ; `modele_norm` : **1 336 modalités** et 6 496 manquantes (contre 1 263 / 6 883) ; `kilometrage` aberrant (> 500 000 km, 239 lignes) mis à NaN puis imputé ; `km_par_an` invalide (âge ≤ 0 ou > 100 000 km/an, 536 lignes) mis à NaN ; **téléphones : 0 restant** dans les textes livrés (masquage systématique, 151 lignes de lots modifiées en mémoire avant écriture). Rapport généré par le script : `reports/preparation_rapport.json`.

## 3. Préparation des données (Phase 3)

`scripts/preprocessing/prepare_data.py` (seuils et année de référence lus depuis `config.yaml`, chap. 4). Chaque étape est comptée dans `reports/preparation_rapport.json` (aucune suppression silencieuse) :

1. **Masquage des téléphones** (regex marocains `+212`/`0[5-7]…` → `[téléphone masqué]`) dans `sujet` et `modele` : 151 lignes modifiées, 0 numéro restant.
2. Concaténation des 252 lots (50 023 lignes) → dédoublonnage `id_annonce` (48 416, −1 607).
3. Suppression des annonces sans prix (11 214) — cible non imputable.
4. Plages métier : prix (389 < 5 000, 120 > 5 000 000) et année (435 hors [1990 ; 2027]) → 36 258 lignes.
5. Kilométrage < 0 exclus ; > 500 000 km → NaN (239 lignes, ligne conservée) ; `km_par_an` → NaN si âge ≤ 0 (507) ou > 100 000 km/an (29).
6. **Marque** extraite du sujet : validation contre les constructeurs connus (marques composées, variantes, alias VW/Range Rover), normalisation, repli marque←modèle non ambigu. **V4** : retrait des préfixes de listing (`1821 - …`), vendeurs (`Stellantis - …`, `Belle …`, `1ère main …`) et emoji, recherche de marque dans les premiers tokens. Résultat : **63 modalités**, couverture **83,4 %**.
7. **`modele_norm`** : premier token significatif du modèle après retrait de la marque, des années, des villes et des mots génériques ; familles composées conservées (« Classe C », « Série 5 », « Range Rover »). **V4** : recherche repositionnée après le token de marque (gère les préfixes). Résultat : **1 336 modalités**.
8. **Enrichissement géographique :** mapping ville → 12 régions (Es-Semara → Laâyoune-Sakia El Hamra, Assa → Guelmim-Oued Noun ajoutées) ; 191 lignes sans région (0,53 %).
9. **Features construites :** `age_vehicule = 2026 − annee` (année de référence **figée** en config — reproductibilité), `km_par_an`.
10. **Aucune ligne supprimée pour feature manquante** : les manquantes sont traitées dans le pipeline (médiane / constante « Inconnu »), ajusté sur le train seul.

## 4. Modélisation (Phase 4) — protocole du chapitre 5

**Protocole (ch. 5, §5.2) :** split train/test **d'abord** en 80/20, **groupé** par quasi-doublons (clé `sujet`, `prix_mad`, `annee`, `kilometrage`, `ville`) : 28 998 train / 7 260 hold-out, 28 411 / 7 103 groupes, **0 groupe partagé** ; validation croisée **GroupKFold 5 plis dans le train seul** pour comparer les familles ; recherche aléatoire (`RandomizedSearchCV`, 8 tirages, CV 3 plis groupée dans le train) sur la meilleure famille ; **hold-out scoré une seule fois** à la fin. Le modèle livré est celui ajusté sur le train (le test n'a jamais servi à le construire).

Préprocesseur (dans le pipeline, jamais ajusté hors train) : médiane+scaling pour le numérique ; constante « Inconnu » + one-hot (`min_frequency=50`, `handle_unknown="ignore"`) pour les catégorielles. **Architecture retenue par la CV : cible `log1p(prix_mad)` et perte L1 (`absolute_error`)** — prédiction inversée par `expm1`.

| Modèle | MAE CV (MAD) | RMSE CV (MAD) | R² CV train (mean ± std) |
|---|---:|---:|---:|
| Baseline (médiane) | 98 708 | 219 369 | −0,043 ± 0,003 |
| Ridge (α=10) | 67 752 | 191 087 | 0,209 ± 0,014 |
| RandomForest | 57 481 | 184 056 | 0,265 ± 0,042 |
| HistGradientBoosting (carré, brut) | 58 798 | 184 139 | 0,265 ± 0,025 |
| HistGradientBoosting (carré, log1p) | 48 314 | 185 390 | 0,256 ± 0,017 |
| HistGradientBoosting (L1, brut) | 46 042 | 186 247 | 0,249 ± 0,018 |
| **HistGradientBoosting (L1, log1p)** | **45 865** | **186 073** | **0,250 ± 0,017** |

Critère de sélection : **MAE minimale en CV groupée** (métrique métier), départage par R². Le quality gate lit `min_r2_cv` (0,20) et `min_r2_holdout` (0,15) (audit D5).
Réglage (recherche aléatoire sur la famille retenue) : `max_iter=800, learning_rate=0.08, max_depth=None, min_samples_leaf=20, l2_regularization=0.0` (MAE CV groupée tune 46 245).

**Hold-out (score unique) : MAE 43 308 MAD, RMSE 176 513 MAD, R² 0,2856, R² log 0,6296** — contre baseline sur le même hold-out : MAE 97 016 MAD, R² −0,043. V4 améliore la V3.1 de −4,4 % en MAE CV et −3,0 % en MAE hold-out, principalement grâce à la récupération de marques/modèles auparavant manquants (couverture marque 77,7 % → 83,4 %).

## 5. Évaluation (Phase 5)

**Métriques (ch. 5)** toujours en MAD et à côté du baseline : MAE (erreur typique, robuste), RMSE (pénalise les grosses erreurs), R² (variance expliquée). Le modèle réduit l'erreur typique de **54 %** par rapport à la médiane.

**Lecture honnête des scores.** R² global 0,286 (R² log 0,630) : la queue droite des prix (> 600 k MAD) pèse lourd dans le R². La MAE (43 308 MAD) reste ≈ 29 % du prix médian : l'estimation est un ordre de grandeur utile pour les gammes courantes, pas une cotation au véhicule près. **Métriques par bande de prix** (hold-out, `models/v3_evaluation.json`) :

| Bande de prix réel | n | MAE (MAD) |
|---|---:|---:|
| < 100 k | 1 782 | 20 119 |
| 100–200 k | 3 230 | 15 069 |
| 200–350 k | 1 595 | 32 553 |
| 350–600 k | 448 | 98 594 |
| > 600 k | 205 | 652 692 |

**Résidus** (`reports/residus.png`) : nuage en entonnoir (l'erreur croît avec le prix) — traité par la cible `log1p`, la perte L1 et un intervalle conditionnel par bande. Pas de structure géographique résiduelle évidente hors effet région déjà modélisé.

**Intervalle de prédiction 80 % conditionnel (`scripts/modeling/evaluate_v3.py`) :**
- Quantiles P10/P90 des résidus **out-of-fold du train** (GroupKFold 5, 28 998 lignes), calculés **par bande de prix prédite** (5 bandes ; seuil 50 résidus OOF par bande) : offsets < 100 k [−17 724 ; +25 240], 100–200 k [−23 787 ; +32 943], 200–350 k [−51 722 ; +83 617], 350–600 k [−100 800 ; +186 844], > 600 k [−175 426 ; +482 334] MAD.
- Couverture mesurée sur le hold-out scellé (jamais utilisée pour calibrer) : **81,1 % globale** ; par bande prédite : < 100 k 80,0 % (n = 1 738), 100–200 k 80,8 % (3 418), 200–350 k 82,5 % (1 660), 350–600 k 81,6 % (401), > 600 k 93,0 % (43, intervalle conservateur car peu d'exemples).
- L'app affiche la couverture mesurée **de la bande de la prédiction** ; l'API renvoie l'intervalle et la `bande_prix` ; sans calibration, l'API répond 503 (aucun repli silencieux ×0,72/×1,28). La règle est partagée via `app/core/domain.py`.
- *Métriques par segment* (`models/segment_metrics.csv`, **72 segments**) : région, tranche de prix réelle, tranche de prix prédite, énergie, boîte, marque. *Prédictions hold-out* (`models/holdout_predictions.csv`, 7 260 lignes).

**Géocodage.** Référentiel de **140 villes marocaines** (latitude/longitude WGS84, alias ajoutés : Skhirat, Inzegan, Arfoud, Jrada, Erfoud, Outat El Haj, Laattaouia, Er-Rich, Bejaad, Ksar es-Seghir…) : **36 027 / 36 258 annonces géocodées (99,4 %)**, 263 villes dans le jeu dont 140 appariées. Les localités absentes sont regroupées par région sur le centroïde régional (« Autres localités »), avec un léger décalage visuel pour ne pas se superposer à la capitale régionale — aucune coordonnée inventée. Sorties : `data/reference/villes_maroc.csv`, `app/data/villes_maroc.csv`, `reports/geocodage_villes.json`. GeoJSON allégé : 4,30 Mo → 0,14 Mo (`scripts/geospatial/simplify_geojson.py`, original dans `_a_supprimer/`).

**Interprétation.**
- *Importance par permutation* (variables brutes, hold-out, `reports/feature_importance.png`) : `annee` (0,216) > `marque` (0,109) > `boite_vitesses` (0,089) > `modele_norm` (0,049) > `kilometrage` (0,015) > `age_vehicule` (0,011) > `energie` (0,009) > `region` (0,002) > `km_par_an` (0,001). La hausse du poids de `marque` confirme l'intérêt de la récupération V4 des marques manquantes. `age_vehicule` reste colinéaire de `annee` ; `region` est conservée pour la carte mais n'est pas un prédicteur fort (constat D4 documenté).
- *SHAP* (`reports/shap_importance.png`, statut `ok` dans les métadonnées) : confirme le poids des variables d'âge/kilométrage et de marque/modèle. Explication locale SHAP dans la carte résultat de l'app (audit O1).

**Adéquation métier.** Prix médians régionaux sur le jeu structuré : Casablanca-Settat 160 000 MAD en tête, Tanger-Tétouan-Al Hoceïma 155 000, Guelmim-Oued Noun 76 500 (faible effectif, 152 annonces) en queue — gradient cohérent avec le parc et la demande. Limite rappelée à l'utilisateur dans l'app : prix affiché ≠ transaction.

## 6. Déploiement (Phase 6, chapitre 6)

1. **Streamlit local** (`streamlit run app/app.py`) — application V4 : routing `st.navigation` / `st.Page` (**7 pages**, URL /, /estimation, /carte-regionale, /points-de-vente, /modele, /donnees, /methodologie) ; design system `app/app.css` (Manrope + JetBrains Mono, palette télémétrie sombre, responsive, contraste texte atténué ≥ 4,5:1) ; graphiques **Plotly** ; cartes **Leaflet 1.9.4 + Leaflet.markercluster 1.5.3** embarquées dans `app/vendor/leaflet` et rendues via `st.iframe` ; fond de carte Esri World Dark Gray Canvas. **App autonome** : tous les artefacts lus sont dans `app/` et synchronisés par `scripts/sync_app_copies.py` (test d'égalité octet pour octet). Chiffres lus depuis les JSON (aucune constante métier en dur). **V4** : export JSON d'une estimation (`st.download_button`), SHAP local et intervalle via `core.domain` ; cartes sans mutation des entrées. Vérifiée par **AppTest** (7 pages + parcours d'estimation + export).
2. **API FastAPI 4.0.0** (`api/main.py`) : `GET /health` (statut, modèle, versions sklearn modèle/serveur + compatibilité, année de référence), `POST /predict` (champs bruts uniquement, validés par `Literal` dynamique sur `REGIONS` ; `age_vehicule`/`km_par_an` refusés en 422 ; intervalle 80 % et `bande_prix` ; 503 si calibration absente), `GET /regions` (agrégats précalculés `models/api_regions_stats.json`, 404 si filtre inconnu). **V4** : règle d'inférence partagée `app/core/domain.py`, en-têtes de sécurité (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`), longueurs maximales validées. Avertissement loggué si version sklearn divergente (audit H4).
3. **Docker** (`docker-compose.yml`, images `4.0`) : `Dockerfile.api` utilise `requirements-api.txt` et copie `api/`, `core/domain.py`, le modèle, les métadonnées, les quantiles et les agrégats régions ; `Dockerfile.app` copie `app/` autonome + `config.yaml`. `docker compose config` valide ; **build non exécuté** (démon Docker arrêté sur la machine — à lancer par l'équipe).
4. **Streamlit Community Cloud / GitHub / Teams** : hors périmètre de cette passe — le repo est prêt localement (`.gitignore`, `.dockerignore`, `.github/workflows/ci.yml`), l'app est autonome (`app/data/`, `app/models/`, `app/vendor/leaflet/`, `app/maroc_regions.geojson`).

Layout conforme au ch. 6 : `config.yaml` lu par les scripts et l'app (seuils, hyperparamètres, quality gate, réglages d'affichage), `requirements.txt` épinglé (versions consignées dans `model_metadata.json`), `requirements-api.txt` minimal, tests exécutables en une commande (`pytest` : **115 tests** — données, préparation unitaire, scraper, modèle + quality gate hold-out rejoué, domaine partagé/parité app-API, calibration par bande, carte 12/12 régions, noyau géographique, estimation/évaluation, graphiques/cartes/SVG, API V4, synchronisation des copies app/, AppTest des 7 pages + export). Un échec de test bloque le déploiement. Pipeline unique : `python scripts/run_all.py` ; CI GitHub Actions fournie.

## 7. Livrables

| Livrable capstone | Emplacement |
|---|---|
| Rapport (cadrage + 6 phases) | `docs/rapport.md` (ce document), `docs/note_cadrage.md` |
| Jeu de données structuré | `data/processed/voitures_propres.csv` (36 258 × 18) |
| Application déployée/documentée | `app/app.py` (V4, 7 pages) + API `api/main.py` (4.0.0) + Docker ; URL à reporter dans `README.md` après déploiement Cloud |
| Soutenance 15 min | `docs/soutenance.md` + `Presentation_Estimation_Prix_V3.pptx` (8 diapositives) |
| Dépôt GitHub | checklist `docs/checklist_github.md` ; envoi Teams `fadil@ehtp.ac.ma` avant le 12/12/2026 |

**Limites générales.** Échantillon Avito (offres, pas transactions) ; Casablanca surreprésentée (36,2 %) ; Sud sous-couvert ; 16,6 % de marques inconnues ; modèle valable pour le millésime de collecte (référence 2026) ; bande > 600 k MAD peu peuplée en hold-out (43 prédictions, intervalle conservateur) ; tests visuels/CDP et build Docker non rejoués dans cette passe (démon Docker arrêté, Chromium non relancé) ; actions externes (GitHub, Streamlit Cloud, noms d'équipe, Teams) restant à faire par l'équipe. Améliorations possibles : extraction fiabilisée des équipements/puissance, `modele` normalisé complet, réentraînement final sur 100 % après scoring (actuellement : train seul, par intégrité du protocole).
