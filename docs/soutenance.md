# Trame de soutenance — 15 minutes (V4.0)

**Projet :** Plateforme d'estimation des prix des voitures d'occasion au Maroc (scraping Avito)
**Cible :** Prix en MAD · **Démarche :** CRISP-DM (6 phases)
**Présentants :** Ahmed Riyad Salghi, Elardi Hind, El Ghabri Hassnae · **Destinataire :** Pr. Abdelhamid Fadil (fadil@ehtp.ac.ma)
**Support :** `Presentation_Estimation_Prix_V3.pptx` (8 diapositives) + démo live de l'application

---

## Plan de la soutenance (15 min + questions)

| Segment | Durée | Contenu | Support |
|---|---|---|---|
| 1. Contexte & problématique | 2 min | Marché de l'occasion au Maroc, absence de référence publique, objectif : estimer le prix en MAD + intervalle 80 % + cartographie régionale | diapo 1-2 |
| 2. Données & collecte (Avito) | 2 min | Source, script de scraping idempotent (log, retries, UA identifiant le script), 50 023 lignes / 48 416 uniques, 36 258 annonces structurées, téléphones masqués, pas de données synthétiques | diapo 3 |
| 3. Préparation (Phase 3) | 2 min | Nettoyage compté (rapport JSON), marques validées (63 modalités, **16,6 % d'inconnues**), enrichissement ville → 12 régions, **140 villes géocodées (99,4 %)**, features âge / km-an / modele_norm nettoyé, téléphones masqués | diapo 4 |
| 4. Modélisation (Phase 4) | 3 min | Baseline, Ridge, Random Forest, HistGradientBoosting ; split **groupé** 80/20 d'abord (anti quasi-doublons), CV GroupKFold 5 plis dans le train seul, hold-out scellé, cible `log1p` + perte L1 retenues en CV | diapo 5 |
| 5. Évaluation & interprétabilité (Phase 5) | 2 min | MAE/RMSE/R² + R² log, métriques par bande de prix, intervalle 80 % **conditionnel par bande** (couverture 81,1 %), 72 segments, permutation + SHAP, limites | diapo 6 |
| 6. Déploiement & démo live (Phase 6) | 3 min | Application V4 : 7 pages, export JSON, API FastAPI 4.0, tests (115 pytest) | diapo 7 + démo `localhost:8501` |
| 7. Conclusion & livrables | 1 min | Rapport, dataset, scripts, app, dépôt GitHub / Streamlit Cloud / Teams | diapo 8 |

**Total : 15 min**

---

## Détail par diapositive

### Diapo 1 — Titre
- Titre du projet (V4.0), nom, filière, encadrant (Pr. Abdelhamid Fadil), date.

### Diapo 2 — Problématique
- « Combien vaut une voiture d'occasion au Maroc ? » : pas de cotation publique fiable, les annonces Avito sont la seule source granulaire.
- Objectif : estimation automatique (prix + intervalle 80 %) + cartographie régionale (choroplèthe + points de vente).

### Diapo 3 — Données
- Scraping Avito (pages de listing, JSON `__NEXT_DATA__`), lots de 200 + checkpoint, idempotent ; journal `scrape.log`, 3 tentatives avec backoff, User-Agent identifiant le script, dédoublonnage par lot.
- 50 023 lignes collectées (252 lots) dont 48 416 annonces uniques ; 11 214 sans prix (23,2 %) analysées ; 36 258 annonces structurées × 18 colonnes.
- Cible : `prix_mad` (MAD). Aucune donnée synthétique. Prix affiché ≠ prix de transaction. Téléphones masqués (0 restant).

### Diapo 4 — Préparation
- Dédoublonnage par `id_annonce`, filtre prix, plages métier (`config.yaml`), marques validées (63 modalités, préfixes de listing/vendeurs retirés), pertes comptées dans `reports/preparation_rapport.json`.
- Enrichissement ville → 12 régions (99,5 % renseignées) ; **140 villes géocodées** (99,4 % des annonces), repli centroïde régional (décalé visuellement pour les agrégats).
- Features : `modele_norm` nettoyé (1 336 modalités), âge (référence 2026 figée), km/an (NaN si âge ≤ 0 ou > 100 000 km/an) ; km aberrants → NaN (imputés par le pipeline). Même règle appliquée à l'inférence par l'app et l'API (`core/domain.py`).

### Diapo 5 — Modélisation
- Familles : Baseline médiane, Ridge, Random Forest, HistGradientBoosting (carré/L1 × brut/log1p) ; **split groupé 80/20 d'abord** (quasi-doublons séparés : 0 groupe partagé, 28 411 / 7 103 groupes), CV GroupKFold 5 plis dans le train seul, recherche aléatoire, hold-out scoré une fois.
- CV train (MAE) : Baseline 98 708 ; Ridge 67 752 ; RandomForest 57 481 ; HGB carré brut 58 798 ; HGB carré log1p 48 314 ; HGB L1 brut 46 042 ; **HGB L1 log1p 45 865** (R² 0,250).
- Modèle livré : **HistGradientBoosting (L1, log1p)** réglé (`max_iter=800, lr=0,08, depth=None, leaf=20, l2=0`) — hold-out : **MAE 43 308 MAD, RMSE 176 513, R² 0,286, R² log 0,630** (baseline 97 016 MAD).

### Diapo 6 — Évaluation
- Interprétation : importance par permutation (année 0,216 > marque 0,109 > boîte 0,089 > modele_norm 0,049 >…) + SHAP ; la récupération de marque en V4 augmente son poids ; `age_vehicule` colinéaire d'`annee`, `region` faible effet propre.
- MAE par bande de prix : < 100 k 20 119 ; 100–200 k 15 069 ; 200–350 k 32 553 ; 350–600 k 98 594 ; > 600 k 652 692 MAD (queue droite).
- **Intervalle 80 % conditionnel par bande de prix prédite** (quantiles des résidus out-of-fold du train, pas de repli silencieux) : couverture hold-out **81,1 %** globale, 80,0 / 80,8 / 82,5 / 81,6 / 93,0 % par bande ; **72 segments**.
- Limites : prix affiché ≠ prix de transaction, MAE ≈ 29 % du prix médian, biais Avito, marque inconnue 16,6 %, bande > 600 k peu peuplée (43 prédictions hold-out).

### Diapo 7 — Démonstration live (application V4)
- Ouvrir `http://localhost:8501` (ou l'URL de déploiement).
- **Accueil** : chiffres clés lus depuis les JSON, marché par millésime, prix médian par région et par marque (Plotly).
- **Estimation de prix** : exemple rapide ou saisie (Dacia Sandero 2020, 60 000 km, Diesel, Manuelle, Casablanca) → **≈ 129 704 MAD**, intervalle 80 % **[105 917 – 162 647]**, couverture de la bande affichée, jauge, historique par millésime, explication SHAP locale, annonces comparables réelles, export JSON.
- **Carte régionale** : choroplèthe Leaflet des 12 régions (prix médian / écart national / volume), filtres marque, modèle, énergie, période ; KPI filtrés sur effectif ≥ 10.
- **Points de vente** : carte Leaflet + **markercluster** (villes géocodées + agrégats régionaux signalés).
- **Modèle & évaluation**, **Données**, **Méthodologie** : scores, bandes, segments, distributions, démarche CRISP-DM et stack.
- Mentionner : API FastAPI 4.0.0 (`/health`, `/predict`, `/regions`), **115 tests pytest**, CI GitHub Actions, tests visuels CDP (dernière exécution V3.0 : 11/11).

### Diapo 8 — Conclusion & livrables
- Rapport, dataset structuré, scripts reproductibles, modèle, application web, présentation.
- Restant à faire (action équipe) : dépôt GitHub, déploiement Streamlit Cloud + URL dans le README, noms d'équipe, envoi Teams `fadil@ehtp.ac.ma`.

---

## 8 questions pièges du jury (et réponses chiffrées)

1. **« Pourquoi R² = 0,29 seulement ? »** — La queue droite (> 600 k MAD, 205 lignes du hold-out) pèse lourd : R² sur `log1p(prix)` = **0,630** ; sur ≤ 600 k MAD le modèle est nettement plus explicatif (MAE 20 119 < 100 k, 15 069 en 100–200 k). Le R² brut est tiré par quelques très grosses erreurs (MAE > 600 k : 652 692 MAD).
2. **« Pourquoi RMSE ≈ 4 × MAE ? »** — RMSE² ≈ MSE, dominé par les 5 % d'erreurs les plus grosses (véhicules de luxe, prix invraisemblables dans la plage 5 k–5 M). La MAE (43 308) est la métrique métier ; les deux sont affichées.
3. **« Le log de la cible a-t-il été testé ? »** — Oui, en CV groupée 5 plis : HGB carré brut 58 798 → carré log1p 48 314 → L1 brut 46 042 → **L1 log1p 45 865** (retenu). Hold-out V4 : MAE **43 308** (vs 44 647 en V3.1), sur un split strict (groupé).
4. **« Vos intervalles 80 % sont-ils vrais sur une Mercedes à 600 k ? »** — En V3.0 non (couverture 8,9 % en 600 k–1 M). En V4 : quantiles **par bande de prix prédite** calibrés sur les résidus out-of-fold du train, couverture mesurée sur hold-out : 80,0 / 80,8 / 82,5 / 81,6 / 93,0 % ; > 600 k sur-couvre (43 cas, intervalle conservateur). L'app affiche la couverture de la bande, pas un 80 % générique.
5. **« Pourquoi 48 416 annonces uniques et pas 50 000 ? »** — 50 023 lignes collectées, 1 607 re-collectes du même `id_annonce` (pagination instable) → 48 416 uniques ; 11 214 sans prix (23,2 %, analyse MAR documentée) → 36 258 lignes structurées. Aucun chiffre maquillé.
6. **« Que valent les 140 villes géocodées ? »** — Référentiel de 140 villes (alias inclus), 36 027 / 36 258 annonces localisées (**99,4 %**) ; 123 petites localités sans coordonnées sont agrégées par région (« Autres localités », position décalée) ; 191 annonces sans région (0,53 %) ne sont pas cartographiées et c'est écrit sous la carte.
7. **« Docker et reproductibilité ? »** — Pipeline unique `python scripts/run_all.py` ; `config.yaml` pour tous les seuils ; versions figées (requirements + `model_metadata.json`) ; `Dockerfile.api` (requirements-api minimal, agrégats + quantiles) et `Dockerfile.app` (app autonome), `docker compose config` valide ; **build non exécuté** ici (démon Docker arrêté) — à lancer par l'équipe. Scraper testé sur fixtures HTML (réseau non sollicité).
8. **« Données personnelles (loi 09-08) ? »** — Les numéros de téléphone présents dans certains sujets sont masqués par regex avant toute analyse (**0 restant**, 151 lignes modifiées, test automatique) ; `sujet`/`lien` ne sont pas des features ; la déclaration de conformité est dans `docs/rapport_collecte.md` §4 (CGU/robots.txt non revérifiés dans cette passe, c'est écrit).

---

## Conseils pour la démo
- Tester l'application avant la soutenance (`streamlit run app/app.py`) ; vérifier l'accès réseau (fond de carte Esri, police Manrope).
- Exemple de véhicule prêt : Dacia Sandero, 2020, 60 000 km, Diesel, Manuelle, Casablanca → **≈ 129 704 MAD**, intervalle 80 % **[105 917 – 162 647]** (bande 100–200 k, couverture hold-out 80,8 %).
- Si le réseau est coupé : les polygones des cartes (GeoJSON allégé 0,14 Mo, embarqué) et les marqueurs restent visibles (Leaflet embarqué localement) ; les graphiques Plotly sont générés côté serveur.
- Présenter les scores avec honnêteté : MAE ≈ 29 % du prix médian, R² 0,286 (R² log 0,630) → outil d'ordre de grandeur et d'intervalle, pas une cotation officielle.
