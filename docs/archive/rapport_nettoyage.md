> **DOCUMENT ARCHIVÉ — OBSOLÈTE (V1/V2, décembre 2026).** Conservé pour traçabilité uniquement. Les chiffres de référence sont ceux de la version V3.1 du 17/12/2026 : voir `docs/rapport.md` et les rapports de phase V3 dans `docs/`.

# Rapport de nettoyage des données (Data Cleaning Report)

> **Mise à jour V2 (13/12/2026)** : ce document de phase est conservé comme trace ; les chiffres de référence actuels sont ceux du jeu final — 50 023 lignes brutes (48 416 uniques), **36 258 lignes structurées**, modèle HistGradientBoosting réglé (hold-out : MAE 59 322 MAD, R² 0,248). Voir `docs/rapport.md` en cas de conflit.

**Projet :** Estimation des prix des voitures d'occasion au Maroc (Avito)  
**Méthodologie :** Chap. 4 du cours (Data Preparation — Partie 1 : Sélectionner & Nettoyer), Pr. Abdelhamid Fadel — EHTP  
**Script :** `scripts/preprocessing/prepare_data.py`  
**Entrée :** `data/raw/lot_*.csv` → **Sortie :** `data/processed/voitures_propres.csv`  
**Date :** décembre 2026

---

## 1. Cinq tâches de préparation (chap. 4)

| Tâche | Ce qui est fait |
|---|---|
| **1. Sélection** | Lignes avec `prix_mad` renseigné ; colonnes pertinentes retenues ; colonnes inutiles écartées |
| **2. Nettoyage** | Dédoublement, types numériques, nettoyage marque, valeurs aberrantes |
| **3. Construction** | `age_vehicule`, `km_par_an`, `prix_10k`, codes catégoriels |
| **4. Intégration** | Jointure ville → région (12 régions du Maroc) |
| **5. Formatage** | Tidy data, snake_case, CSV encodé UTF-8 |

## 2. Sélection des lignes et colonnes (chap. 4)

### Critères de sélection
| Critère | Application |
|---|---|
| Pertinence | Variables liées au prix (marque, année, km, énergie, boîte, ville, région) |
| Étendue | Maroc, 12 régions, annonces récentes |
| Qualité | Lignes sans prix exclues (cible manquante) |
| Vie privée (Law 09-08) | Téléphone, nom, e-mail du vendeur **non conservés** |

### Résultat (sur l'échantillon de 7 575 lignes structurées)
- Lignes avec prix : 7 575 (après filtre "prix requis")
- Lignes sans prix : supprimées (justifié : le prix est la cible, non imputable)
- Doublons `id_annonce` : supprimés (garder la première occurrence)

> Règle du cours : **jamais de suppression silencieuse**. Chaque ligne exclue est comptée et justifiée dans ce rapport.

## 3. Nettoyage détaillé

### 3.1 Déduplication
- Standardisation **avant** dédoublement (trim, casse, accents).
- Clé de dédoublement : `id_annonce`.
- Règle : garder la première occurrence.
- Nombre de doublons supprimés : documenté à chaque exécution du script (log console).

### 3.2 Types et schéma (vérifications "fail loudly")
```python
assert df["id_annonce"].notna().all()
assert df["prix_mad"].dropna().between(5000, 5_000_000).all()
assert df["annee"].dropna().between(1990, 2027).all()
assert not df.duplicated(["id_annonce"]).any()
```
- Les assertions échouent tôt et fort si la qualité se dégrade (chap. 4).

### 3.3 Valeurs manquantes
| Stratégie | Quand | Application |
|---|---|---|
| Suppression de ligne | Cible manquante | `prix_mad` manquant → ligne supprimée (justifié) |
| Suppression de colonne | Colonne quasi vide, non essentielle | Aucune (toutes les colonnes retenues sont utiles) |
| Indicateur de manquante | Avant remplissage | `region_missing` = 1 si région absente |

> Règle du cours : toujours ajouter un **indicateur de manquante** avant tout remplissage.

### 3.4 Valeurs aberrantes (détection → traitement)

| Diagnostic | Action | Justification |
|---|---|---|
| Erreur de données | Corriger ou mettre à manquantes | Prix à 12 M MAD (évidentement faux) |
| Réel, hors périmètre | Exclure avec justification écrite | Année > 2027 (impossible) |
| Réel, dans le périmètre | Garder ; méthodes robustes ou transform | Kilométrage élevé sur véhicule ancien |
| Queue lourde | Winsorisation (clipping aux percentiles) | Prix max 27,5 M MAD → clipper ou log-transformer |

> Règle du cours : **jamais supprimer en silence**. Chaque ligne exclue est comptée et justifiée.

### 3.5 Valeurs incohérentes
| Problème | Nettoyage appliqué |
|---|---|
| Casse / espaces | `str.strip().str.lower()` sur ville et marque |
| Variantes d'orthographe | Mapping de normalisation |
| Séparateur décimal | `pd.to_numeric` après remplacement virgule → point |
| Codes marque aberrants | Rejet des valeurs < 2 caractères ou mots interdits ("modèle", "casablanca", etc.) |

### 3.6 Enrichissement géographique (intégration)
- Mapping ville → 12 régions du Maroc (découpage officiel 2015).
- 605 annonces sans région identifiée → conservées avec indicateur `region` manquant.
- Pas de coordonnées GPS brutes (géocodage ville → région uniquement, pas de Nominatim pour éviter la dépendance réseau et la loi 09-08 sur la localisation précise).

## 4. Enregistrement des étapes
- Le script `prepare_data.py` est **idempotent** : relançable, reconstruit le fichier structuré à partir des fichiers bruts.
- Chaque étape est loggée (nombre de lignes avant/après).
- Le fichier de sortie est typé, encodé UTF-8, au format CSV (tidy data).

## 5. Suivi des exclusions (à remplir à chaque exécution)
| Étape | Lignes avant | Lignes après | Lignes exclues | Motif |
|---|---|---|---|---|
| Chargement brut | — | — | — | — |
| Déduplication `id_annonce` | — | — | — | Doublon |
| Filtre "prix requis" | — | — | — | Cible manquante |
| Filtrage année [1990, 2027] | — | — | — | Hors périmètre |
| Filtrage prix [5 000, 5 000 000] | — | — | — | Outlier |
