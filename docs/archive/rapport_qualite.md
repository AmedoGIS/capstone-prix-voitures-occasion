> **DOCUMENT ARCHIVÉ — OBSOLÈTE (V1/V2, décembre 2026).** Conservé pour traçabilité uniquement. Les chiffres de référence sont ceux de la version V3.1 du 17/12/2026 : voir `docs/rapport.md` et les rapports de phase V3 dans `docs/`.

# Rapport de qualité des données (Data Quality Report)

> **Mise à jour V2 (13/12/2026)** : ce document de phase est conservé comme trace ; les chiffres de référence actuels sont ceux du jeu final — 50 023 lignes brutes (48 416 uniques), **36 258 lignes structurées**, modèle HistGradientBoosting réglé (hold-out : MAE 59 322 MAD, R² 0,248). Voir `docs/rapport.md` en cas de conflit.

**Projet :** Estimation des prix des voitures d'occasion au Maroc (Avito)  
**Méthodologie :** Chap. 3 du cours (Data Understanding — Partie 6 : Vérifier), Pr. Abdelhamid Fadel — EHTP  
**Jeu de données :** `data/raw/` (brut) → `data/processed/voitures_propres.csv` (structuré)  
**Date :** décembre 2026

---

## 1. Problèmes de qualité détectés (chap. 3)

| Problème | Exemple dans ce projet | Comment le détecter |
|---|---|---|
| Valeurs manquantes | 82 annonces sans prix sur 228 (échantillon initial) | `df.isna().sum()` |
| Codes manquants | −999, "NA", "ND" (si présents) | `(df == -999).sum()` |
| Doublons | Même annonce collectée 2 fois | `df.duplicated("id_annonce").sum()` |
| Valeurs hors plage | Prix à 27 500 000 MAD ; année > 2027 | `df.query("prix > 5 000 000")` |
| Codes incohérents | "Casa" vs "Casablanca" ; "DIESEL" vs "diesel" | `s.str.strip().str.lower().value_counts()` |
| Valeurs aberrantes | Kilométrage à 0 km sur véhicule de 2010 | Règle de Tukey (IQR), z-score, seuils métier |
| Géométrie invalide | N/A (pas de géométrie brute) | `(~gdf.is_valid).sum()` |
| Problème de CRS | N/A (pas de coordonnées GPS) | `gdf.crs`, `gdf.total_bounds` |

À ce stade on **détecte et documente** ; la correction est du ressort de la préparation (chap. 4).

## 2. Pourquoi les valeurs sont manquantes ? (chap. 3)

| Mécanisme | Exemple probable | Conséquence |
|---|---|---|
| MCAR | Échec aléatoire d'extraction d'une annonce | Suppression acceptable (peu biaisant) |
| MAR | Prix manquant plus souvent sur les vieux modèles | Imputation par groupe ou suppression avec justification |
| MNAR | Prix très élevé volontairement masqué ("prix sur demande") | Ne pas imputer ; documenter comme limite |

Dans ce projet, les annonces sans prix sont supprimées (le prix est la cible) — c'est une suppression justifiée car non imputable.

## 3. Détection des valeurs aberrantes (chap. 3)

| Méthode | Application |
|---|---|
| Règle de Tukey (IQR) | Hors `[Q1 − 1,5×IQR ; Q3 + 1,5×IQR]` pour le prix et le kilométrage |
| Z-score | \|z\| > 3 pour les variables approximativement normales |
| Seuils métier | Année ∈ [1990, 2027] ; kilométrage ≥ 0 ; prix ∈ [5 000, 5 000 000] MAD |

## 4. Rapport qualité détaillé (Variable | Missing | Invalid | Outliers | Status | Décision)

| Variable | Missing | Invalid | Outliers | Status | Décision pour la préparation |
|---|---|---|---|---|---|
| `id_annonce` | 0 % | 0 | — | OK | Conserver comme clé |
| `sujet` | 0 % | 0 | — | OK | Conserver (texte brut) |
| `marque` | 0 % | parsing perfectible | — | Warning | Nettoyer (rejeter valeurs aberrantes) |
| `prix_mad` | ~36 % (brut) | 0 | Max 27,5 M MAD | Warning | Supprimer les sans prix ; traiter les extrêmes |
| `année` | 0 % | 0 | Année > 2027 | Warning | Filtrer [1990, 2027] |
| `kilométrage` | 0 % | 0 | Queue à droite | OK | Winsoriser ou garder avec robustesse |
| `boite_vitesses` | 0 % | 0 | — | OK | Encoder (ordinal) |
| `énergie` | 0 % | 0 | — | OK | Encoder (nominal) |
| `ville` | 0 % | 0 | — | OK | Mapping ville → région |
| `région` | ~8 % | 0 | — | Warning | Indicateur "non renseigné" |
| `date_collecte` | 0 % | 0 | — | OK | Conserver (UTC) |

## 5. Décision Go / No-Go (chap. 3)

| Critère | Réponse |
|---|---|
| Représentatif ? | Oui pour les annonces Avito ; non pour le marché de transaction réel |
| Suffisant ? | 7 575 lignes structurées (échantillon) → en cours d'extension à 50k-100k |
| Qualité acceptable ? | Oui pour un prototype étudiant, avec limites documentées |

**Décision : GO** (avec réserves documentées — voir rapport complet).

## 6. Ce qui est détecté vs ce qui sera corrigé
- Déjà détecté et documenté : manquants, doublons, outliers, codes incohérents, région inconnue.
- À corriger en préparation (chap. 4) : suppression des sans prix, dédoublement, nettoyage marque, winsorisation des extrêmes, encodage, feature engineering.
