> **DOCUMENT ARCHIVÉ — OBSOLÈTE (V1/V2, décembre 2026).** Conservé pour traçabilité uniquement. Les chiffres de référence sont ceux de la version V3.1 du 17/12/2026 : voir `docs/rapport.md` et les rapports de phase V3 dans `docs/`.

# Rapport d'exploration des données (Data Exploration Report)

> **Mise à jour V2 (13/12/2026)** : ce document de phase est conservé comme trace ; les chiffres de référence actuels sont ceux du jeu final — 50 023 lignes brutes (48 416 uniques), **36 258 lignes structurées**, modèle HistGradientBoosting réglé (hold-out : MAE 59 322 MAD, R² 0,248). Voir `docs/rapport.md` en cas de conflit.

**Projet :** Estimation des prix des voitures d'occasion au Maroc (Avito)  
**Méthodologie :** Chap. 3 du cours (Data Understanding — Parties 4-5 : EDA & Visualisation), Pr. Abdelhamid Fadel — EHTP  
**Jeu de données :** `data/processed/voitures_propres.csv` (7 575 lignes)  
**Date :** décembre 2026

---

## 1. Principes d'EDA appliqués (chap. 3)

| Principe | Application dans ce projet |
|---|---|
| Partir des questions | Prix moyen par région ? Influence de l'année et du kilométrage ? Diesel vs Essence ? |
| Plot before you compute | Histogrammes, box plots, cartes choroplèthe avant tout calcul |
| Simple → complexe | Univarié, puis bivarié, puis multivarié |
| Être sceptique | Chaque surprise (prix à 27,5 M MAD) est vérifiée avant d'être retenue |
| Itérer | Chaque réponse fait émerger de nouvelles questions |
| L'écrire par écrit | Ce rapport consigne chaque découverte avec sa preuve |

## 2. Exploration univariée (chap. 3)

| Variable | Observations clés | Graphique pertinent |
|---|---|---|
| `prix_mad` | Médiane 163 000 MAD ; queue à droite forte ; max 27,5 M MAD (outlier probable) | Histogramme + box plot |
| `année` | Concentration 2015-2023 ; quelques véhicules anciens (< 2000) | Bar chart |
| `kilométrage` | Concentration 40 000-120 000 km ; queue à droite | Histogramme |
| `énergie` | Diesel largement majoritaire | Bar chart des fréquences |
| `boite_vitesses` | Automatique majoritaire | Bar chart |
| `région` | Casablanca-Settat dominant (37 %) ; Sud sous-représenté | Bar chart / carte |

## 3. Exploration bivariée (chap. 3)

| Paire de variables | Résumé numérique | Graphique | Constat |
|---|---|---|---|
| `année` × `prix_mad` | Corrélation positive (Spearman) | Scatter plot | Les véhicules plus récents sont plus chers |
| `kilométrage` × `prix_mad` | Corrélation négative | Scatter plot | Plus le kilométrage est élevé, plus le prix baisse |
| `énergie` × `prix_mad` | Statistiques par groupe | Box plot par groupe | Diesel légèrement plus cher en moyenne (gammes supérieures) |
| `région` × `prix_mad` | Médiane par région | Choroplèthe + bar chart | Casablanca et Rabat plus chers en moyenne |
| `boite_vitesses` × `prix_mad` | Statistiques par groupe | Box plot | Automatique plus cher (véhicules récents) |

> **Rappel méthodologique (chap. 3) :** corrélation ≠ causation. Le lien prix ↔ kilométrage est confondu par l'année du véhicule.

## 4. Exploration spatiale (carte choroplèthe — chap. 3)
- Carte produite : `reports/` / onglet "Carte choroplèthe" de l'application Streamlit.
- Règle du cours respectée : **taux / médiane, pas de nombres bruts**, sur une choroplèthe.
- Classes : 5 à 7 classes (Quantiles ou Natural Breaks).
- Légende avec unités (MAD), échelle de couleur séquentielle (jaune → rouge), source et date affichées.
- Constat : prix médian les plus élevés dans Casablanca-Settat et Rabat-Salé-Kénitra ; régions du Sud sous-représentées (moins d'annonces → médiane moins fiable).

## 5. Tableau d'exploration (Question | Evidence | Finding | Next step — chap. 3)

| Question | Evidence | Finding | Next step |
|---|---|---|---|
| Le prix varie-t-il selon l'année ? | Scatter plot année × prix | Relation positive claire | Garder `année` comme prédicteur |
| Le prix baisse-t-il avec le kilométrage ? | Scatter plot km × prix | Relation négative | Garder `kilométrage` comme prédicteur |
| Le prix médian diffère-t-il par région ? | Choroplèthe + box plot | Oui : Casablanca/Rabat plus cher | Garder `région` comme prédicteur ; ajouter indicateur "région inconnue" |
| La distribution du prix est-elle symétrique ? | Histogramme + médiane vs moyenne | Queue à droite (asymétrie forte) | Envisager log(prix) ou cible transformée (chap. 4) |
| Y a-t-il des valeurs aberrantes de prix ? | Box plot ; max 27,5 M MAD | Oui, valeurs extrêmes | Traiter en préparation (winsorisation ou exclusion justifiée) |

## 6. Pièges d'exploration évités (chap. 3)
- [ ] **Corrélation ≠ causation** : année et kilométrage sont confondus.
- [ ] **Simpson's paradox** : vérifier si le lien énergie-prix tient au sein de chaque région.
- [ ] **MAUP** : les régions sont des unités administratives fixes ; pas d'agrégation à plusieurs échelles.
- [ ] **Overplotting** : trop de points sur le scatter prix × km → utiliser échantillon ou hexbin si nécessaire.
- [ ] **MAUP / couverture inégale** : les régions du Sud ont peu d'annonces → leur médiane est moins fiable (indiquer la taille de l'échantillon sur la carte).
