# Plan 001 — V4.0 : correctif train/serve, règles métier partagées et données

## Statut
- Priorité : P1
- Effort : M
- Risque : MED (changement de données → ré-entraînement)
- Dépend de : aucun
- Catégorie : correctness, data, api, dx
- Baseline : 107 tests passés (`pytest -q`, 17,65 s) sur `Capstone v4` copiée de V3.1

## Findings retenus

| ID | Sévérité | Preuve | Impact | Correctif |
|---|---|---|---|---|
| C1 | Critical | `scripts/preprocessing/prepare_data.py:491-495` vs `api/main.py:133` / `app/core/predict.py:13` | À l'entraînement, `km_par_an` = NaN si âge ≤ 0 ou > 100 000 km/an ; à l'inférence, division par `max(age, 1)` sans plafond → *train/serve skew* sur 507 lignes 2026 et les véhicules à fort km/an. | `app/core/domain.py` : règle unique, `NaN` si âge ≤ 0 ou ratio > seuil ; app + API l'utilisent ; `km_par_an_max` dans `model_metadata.json`. |
| C2 | High | `api/main.py:96` vs `app/core/predict.py:63` | Deux implémentations de l'intervalle 80 % et des features dérivées pouvaient diverger. | Suppression des copies ; import de `core.domain` dans les deux ; test de parité app/API. |
| C3 | High | `prepare_data.py:254-278` sur les sujets préfixés | 8 094 marques manquantes (22,3 %) : « Stellantis - RENAULT Clio », « 1821 - Nissan Juke », « 1ère main MERCEDES » non reconnus. | Nettoyage des préfixes + recherche de marque/modèle dans les premiers tokens ; extraction du modèle repositionnée après la marque. |
| C4 | High | `app/core/maps.py:232-244` | `build_store_map_html` mutait la liste de points reçue (`p["color"]`). | Copie locale des dicts ; test d'immutabilité. |
| C5 | High | absence de CI / `.editorconfig` / `.env.example` | Aucune vérification automatique en push/PR. | Workflow GitHub Actions épinglé par SHA, `.editorconfig`, `.env.example`. |
| C6 | Nice | `app/views/estimation.py` | Pas d'export du résultat d'estimation. | Bouton `st.download_button` JSON + test AppTest. |
| C7 | High | `api/main.py` | Surface API sans en-têtes de durcissement ; champs texte non bornés. | Middleware d'en-têtes + `max_length` ; test dédié. |
| C8 | Nice | docs/versions | README, model card, soutenance et journaux restés V3.1. | Mise à jour V4.0 et chiffres vérifiés. |

## Étapes exécutées

1. Créer `app/core/domain.py` (régions, `derived_features`, `build_feature_frame`, `prediction_band`, `prediction_interval`).
2. Migrer `app/core/predict.py`, `app/views/estimation.py` et `api/main.py` vers ce module ; `km_par_an_max` dans les métadonnées.
3. Renforcer `nettoyer_marque` / `extraire_modele_norm` dans `prepare_data.py` ; tests unitaires.
4. Corriger la mutation dans `maps.py` ; test d'immutabilité.
5. Ajouter export JSON, CI, `.editorconfig`, `.env.example`.
6. Régénérer les données (`prepare_data.py`), résumé, agrégats, ré-entraîner (`train_models.py`), évaluer (`evaluate_v3.py`), synchroniser `app/`.
7. Mettre à jour tests et documentation ; exécuter `pytest -q`.

## Vérifications

- `pytest -q` → **115 passed**, exit 0, aucun crash pyarrow.
- `prepare_data.py` → 36 258 × 18 ; marque manquante 16,6 % (6 003) ; `modele_norm` 1 336 modalités.
- `train_models.py` → CV MAE 45 865 ; hold-out MAE 43 308, RMSE 176 513, R² 0,2856.
- `evaluate_v3.py` → couverture 81,1 %, 72 segments, version V4.0.
- `tests/test_sync.py` → copies `app/` synchronisées.

## Hors périmètre / risques résiduels

- Build Docker non exécuté (démon arrêté) ; `docker compose config` non rejoué dans cette passe.
- Tests visuels CDP non rejoués (Chromium non relancé).
- Déploiement GitHub / Streamlit Cloud / Teams : actions équipe.
