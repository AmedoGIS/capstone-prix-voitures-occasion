> **DOCUMENT ARCHIVÉ — OBSOLÈTE (V1/V2, décembre 2026).** Conservé pour traçabilité uniquement. Les chiffres de référence sont ceux de la version V3.1 du 17/12/2026 : voir `docs/rapport.md` et les rapports de phase V3 dans `docs/`.

# Rapport de description des données (Data Description Report)

> **Mise à jour V2 (13/12/2026)** : ce document de phase est conservé comme trace ; les chiffres de référence actuels sont ceux du jeu final — 50 023 lignes brutes (48 416 uniques), **36 258 lignes structurées**, modèle HistGradientBoosting réglé (hold-out : MAE 59 322 MAD, R² 0,248). Voir `docs/rapport.md` en cas de conflit.

**Projet :** Estimation des prix des voitures d'occasion au Maroc (Avito)  
**Méthodologie :** Chap. 3 du cours (Data Understanding — Partie 1 : Décrire), Pr. Abdelhamid Fadel — EHTP  
**Jeu de données :** `data/processed/voitures_propres.csv` (7 575 lignes structurées, 22 colonnes)  
**Date :** décembre 2026

---

## 1. Questions à se poser sur chaque dataset (chap. 3)

| Question | Réponse pour ce projet |
|---|---|
| **Granularité** | Une ligne = une annonce de voiture d'occasion sur Avito |
| **Taille** | 7 575 lignes × 22 colonnes |
| **Clés** | `id_annonce` identifie un enregistrement (unique après dédoublement) |
| **Types** | `prix_mad` (numérique), `année` (numérique), `kilométrage` (numérique), `marque`/`énergie`/`boite_vitesses`/`ville`/`région` (catégorielles) |
| **Unités** | Prix en MAD ; kilométrage en km ; année (calendrier) ; puissance fiscale en CV |
| **Codes** | `marque_code`, `énergie_code`, `boite_vitesses_code`, `région_code` (entiers encodés) |
| **Espace** | Maroc ; 12 régions + ville ; pas de coordonnées GPS (géocodage ville → région par mapping) |
| **Temps** | `date_collecte` (UTC, collecte décembre 2026) ; `date_annonce` (relative, ex. "il y a 10 heures") |

## 2. Aperçu rapide (first look, chap. 3)

```text
Shape : (7575, 22)
Colonnes : id_annonce, sujet, marque, modele, prix_mad, prix_10k, annee,
           kilometrage, age_vehicule, km_par_an, boite_vitesses, energie,
           ville, region, city_id, area_id, marque_code, energie_code,
           boite_vitesses_code, region_code, date_collecte, lien
```

- Pas de doublon d'`id_annonce` (déjà dédoublonné).
- `prix_mad` : 7 575 valeurs présentes (filtre "prix requis" appliqué).
- Variables clés sans valeur manquante : `id_annonce`, `sujet`, `marque`, `prix_mad`, `année`, `kilométrage`, `boite_vitesses`, `énergie`, `ville`, `date_collecte`, `lien`.
- `région` : 605 valeurs manquantes (ville non cartographiée dans le mapping des 12 régions).

## 3. Types de variables (chap. 3)

| Variable | Échelle | Nature | Unité | Opérations | Résumé typique |
|---|---|---|---|---|---|
| marque | Nominal | Catégorie sans ordre | — | = ≠ | Mode, fréquences |
| énergie | Nominal | Catégorie sans ordre | — | = ≠ | Mode, fréquences |
| boite_vitesses | Ordinal | Catégorie ordonnée (Manuelle < Automatique) | — | < > | Médiane, percentiles |
| année | Interval | Nombre, zéro arbitraire | Année | + − | Moyenne, écart-type |
| kilométrage | Ratio | Nombre, zéro vrai | km | × ÷ | Moyenne, CV, ratios |
| prix_mad (cible) | Ratio | Nombre, zéro vrai | MAD | × ÷ | Moyenne, CV, ratios |
| puissance fiscale | Ratio | Nombre | CV | × ÷ | Moyenne |

## 4. Statistiques descriptives (cible prix en MAD)

| Mesure | Valeur | Interprétation |
|---|---|---|
| Moyenne | ~215 379 MAD | Tirée vers le haut par les véhicules de luxe |
| Médiane | ~163 000 MAD | Prix typique d'une annonce (robuste) |
| Écart-type | ~420 079 MAD | Forte dispersion (parc hétérogène) |
| Min | 12 000 MAD | Véhicule bas de gamme / à rénover |
| Max | 27 500 000 MAD | Valeur extrême (voiture de luxe) — à vérifier (outlier) |
| Asymétrie | Forte (queue à droite) | Distribution log-normale typique des prix |

> La médiane est préférée à la moyenne pour décrire le prix typique (données asymétriques, chap. 3).

## 5. Répartition par catégorie (effectifs)

| Région | Annonces |
|---|---|
| Casablanca-Settat | 2 807 |
| Rabat-Salé-Kénitra | 1 270 |
| Fès-Meknès | 748 |
| Tanger-Tétouan-Al Hoceïma | 707 |
| Marrakech-Safi | 686 |
| Souss-Massa | 408 |
| Oriental | 182 |
| (autres régions) | < 100 chacune |
| Région non identifiée | 605 |

| Énergie | Annonces |
|---|---|
| Diesel | majoritaire |
| Essence | minoritaire |
| Hybride | résiduel |

| Boîte de vitesses | Annonces |
|---|---|
| Automatique | majoritaire |
| Manuelle | minoritaire |

## 6. Sanity checks spatiaux (chap. 3 — "Map it first")
- Pas de coordonnées GPS brutes : géocodage ville → région par mapping manuel.
- 605 annonces sans région identifiée (ville absente du mapping) → à compléter ou à traiter comme "non renseigné".
- Couverture inégale : densité forte à Casablanca, faible dans le Sud (Dakhla, Guelmim) → biais d'échantillonnage géographique à documenter.

## 7. Sanity checks temporels (chap. 3)
- Période : décembre 2026 (collecte unique, pas de série temporelle).
- Fréquence : irrégulière (date d'annonce relative).
- Pas de saisonnalité exploitable sur une seule vague de collecte.

## 8. Go / No-Go (chap. 3)
**Go** avec réserves :
- Données représentatives du marché des annonces Avito (pas du marché réel de transaction).
- Couverture géographique inégale (biais Casablanca).
- Prix affichés (biais de déclaration).
- Suffisant pour un prototype étudiant et une soutenance ; pas pour une cotation commerciale officielle.
