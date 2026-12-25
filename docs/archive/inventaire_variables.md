> **DOCUMENT ARCHIVÉ — OBSOLÈTE (V1/V2, décembre 2026).** Conservé pour traçabilité uniquement. Les chiffres de référence sont ceux de la version V3.1 du 17/12/2026 : voir `docs/rapport.md` et les rapports de phase V3 dans `docs/`.

# Inventaire des variables (Variable Inventory)

> **Mise à jour V2 (13/12/2026)** : ce document de phase est conservé comme trace ; les chiffres de référence actuels sont ceux du jeu final — 50 023 lignes brutes (48 416 uniques), **36 258 lignes structurées**, modèle HistGradientBoosting réglé (hold-out : MAE 59 322 MAD, R² 0,248). Voir `docs/rapport.md` en cas de conflit.

**Projet :** Estimation des prix des voitures d'occasion au Maroc (Avito)  
**Méthodologie :** Chap. 4 du cours (Data Preparation — Axis 3.1), Pr. Abdelhamid Fadel — EHTP  
**Statut :** Livrable, mis à jour à chaque nouvelle feature  
**Date :** décembre 2026

---

## 1. Variables du jeu de données final

| Variable | Rôle | Type | Unité | Intervalle observé | Note |
|---|---|---|---|---|---|
| `id_annonce` | Clé | Texte | — | — | Identifiant unique Annonce (non utilisé comme feature) |
| `sujet` | Texte brut | Texte | — | — | Titre de l'annonce Avito (non modélisé directement) |
| `marque` | Feature | Nominal | — | — | Constructeur (nettoyé, valeurs aberrantes rejetées) |
| `modèle` | Feature | Texte | — | — | Modèle/version (texte brut, peu structuré) |
| `prix_mad` | **Cible** | Ratio | MAD | 5 000 – 5 000 000 (V2) | Prix affiché sur Avito (≠ prix de transaction réel) |
| `modele_norm` | Feature (construite) | Nominal | — | 1ᵉʳ token du modèle (V2) |
| `année` | Feature | Interval | Année | 1990 – 2027 | Première mise en circulation |
| `kilométrage` | Feature | Ratio | km | 0 – 500 000 | Kilométrage au compteur |
| `age_vehicule` | Feature (construite) | Ratio | Année | — | `année_courante − année` |
| `km_par_an` | Feature (construite) | Ratio | km/an | — | `kilométrage / age_vehicule` |
| `boite_vitesses` | Feature | Ordinal | — | Manuelle < Automatique | Ordre réel |
| `energie` | Feature | Nominal | — | — | Essence / Diesel / Hybride / Électrique / GPL |
| `ville` | Feature | Nominal | — | — | Ville de l'annonce |
| `région` | Feature | Nominal | — | 12 régions du Maroc | Enrichie depuis `ville` |
| `city_id` | Identifiant | Texte | — | — | Identifiant ville Avito |
| `area_id` | Identifiant | Texte | — | — | Identifiant zone Avito |

| `energie_code` | Feature encodée | Entier | — | — | Code catégorie `énergie` |
| `boite_vitesses_code` | Feature encodée | Entier | — | — | Code catégorie `boite_vitesses` |
| `région_code` | Feature encodée | Entier | — | — | Code catégorie `région` |
| `date_collecte` | Métadonnée | Datetime | UTC | — | Date/heure de scraping |
| `lien` | Métadonnée | Texte | URL | — | URL de l'annonce source (traçabilité) |

## 2. Dictionnaire des rôles (chap. 4)

| Terme | Définition dans ce projet |
|---|---|
| Observation | Une ligne = une annonce de voiture |
| Variable | Une mesure brute (prix, année, km, etc.) |
| Feature | Une variable préparée pour le modèle (encodée, transformée) |
| Cible (`target`) | Ce qu'on prédit : `prix_mad` — jamais une feature |

## 3. Variables redondantes, irrelevantes ou leakers (chap. 4)

| Catégorie | Exemple | Décision |
|---|---|---|
| Redondante | `prix_mad` et `prix_10k` (même info, réscalée) | `prix_10k` uniquement pour stabilité numérique du modèle ; `prix_mad` conservée pour lisibilité |
| Irrelevante | `sujet`, `lien`, `date_collecte` | Conservées comme métadonnées/traçabilité, non passées au modèle |
| Identifiant | `id_annonce`, `city_id`, `area_id` | Non utilisées comme features (pas de signification pour le modèle) |
| Proxy cible | Aucune identifiée | — |

## 4. Unités et signification métier (chap. 4)
Toutes les unités sont enregistrées ci-dessus. `prix_mad` est en dirhams marocains (MAD), la monnaie utilisée sur Avito Maroc. La puissance fiscale est en CV (chevaux fiscaux marocains).
