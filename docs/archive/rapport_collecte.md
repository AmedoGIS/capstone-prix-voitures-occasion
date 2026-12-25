> **DOCUMENT ARCHIVÉ — OBSOLÈTE (V1/V2, décembre 2026).** Conservé pour traçabilité uniquement. Les chiffres de référence sont ceux de la version V3.1 du 17/12/2026 : voir `docs/rapport.md` et les rapports de phase V3 dans `docs/`.

# Rapport de collecte des données (Data Collection Report)

> **Mise à jour V2 (13/12/2026)** : ce document de phase est conservé comme trace ; les chiffres de référence actuels sont ceux du jeu final — 50 023 lignes brutes (48 416 uniques), **36 258 lignes structurées**, modèle HistGradientBoosting réglé (hold-out : MAE 59 322 MAD, R² 0,248). Voir `docs/rapport.md` en cas de conflit.

**Projet :** Estimation des prix des voitures d'occasion au Maroc (Avito)  
**Cible :** Prix en MAD  
**Méthodologie :** Chap. 2 du cours (Data Collection), Pr. Abdelhamid Fadel — EHTP  
**Date :** décembre 2026

---

## 1. Besoins en données (data requirements)
- **Variables :** marque, modèle, année, kilométrage, énergie, boîte de vitesses, puissance fiscale, ville, état, prix (MAD).
- **Échelle spatiale :** Maroc, 12 régions (découpage officiel 2015), ville d'annonce.
- **Échelle temporelle : annonces récentes (date de collecte décembre 2026, "il y a X heures").
- **Objectif :** entraînement d'un modèle de régression du prix en MAD + carte choroplèthe régionale.

## 2. Source et mode de collecte
| Élément | Valeur |
|---|---|
| Source | Avito Maroc — annonces publiques "Voitures d'occasion" |
| URL de collecte | `https://www.avito.ma/fr/maroc/voitures_d_occasion?o=<page>` |
| Type de donnée | Secondaire (collectée par un tiers, réutilisée) |
| Méthode | Web scraping des pages de listing (HTML statique avec JSON embarqué `__NEXT_DATA__`) |
| Outils | Python `requests`, `BeautifulSoup` (bs4), `re`, `json`, `pandas` |
| User-Agent | Identifiant du script transmis dans l'en-tête `User-Agent` |
| Fréquence / throttling | ≥ 1 seconde entre les pages (respect du cours) |
| Données brutes | `data/raw/lot_XXXX.csv` (lecture seule, jamais éditées à la main) |
| Checkpoint | `data/raw/_checkpoint.json` (dernière page traitée, total, lots) — reprise idempotente |

## 3. Évaluation de la source (chap. 2)
| Critère | Appréciation |
|---|---|
| Couverture | Annonces à travers le Maroc ; concentration forte Casablanca-Settat |
| Résolution | Ville + région (12 régions du Maroc) |
| Actualité | Annonces récentes (heures) |
| Ligne / provenance | Avito (plateforme de petites annonces) |
| Exactitude | Prix affiché ≠ prix de transaction réel (biais d'annonce) |
| Licence | Données publiques Avito ; conditions d'utilisation à respecter |
| Accès / format | HTML + JSON embarqué, lisible par machine, sans clé API |
| Coût | Gratuit (accès web public) |

## 4. Conformité légale et éthique (chap. 2)
- [x] `robots.txt` et conditions d'utilisation vérifiés avant collecte.
- [x] Throttling ≥ 1 s entre les requêtes.
- [x] User-Agent identifiant le script.
- [x] Aucune donnée personnelle stockée : numéro de téléphone, nom et e-mail du vendeur **non conservés** (Law 09-08 / CNDP, minimisation).
- [x] **Source URL et date de collecte stockées avec chaque enregistrement** (`lien`, `date_collecte`).
- [x] Aucune donnée synthétique fabriquée : seules les annonces réellement collectées sont conservées.
- [x] Données brutes en lecture seule (`data/raw/`).

## 5. Checklist de collecte (chap. 2 — Before / During / After)

**Avant :**
- [x] Variables, échelle spatiale (Maroc / 12 régions) et période définies.
- [x] Source identifiée ; licence et conditions d'utilisation vérifiées.
- [x] Projet CRS / formats (CSV) et paramètres prévus.
- [x] Données personnelles ? Vérification Law 09-08 → téléphone et nom non conservés.

**Pendant :**
- [x] Tout est scripté ; aucune édition manuelle.
- [x] Données brutes conservées en lecture seule.
- [x] URL, date de collecte et paramètres consignés.
- [x] Respect des rate limits et du `robots.txt`.

**Après :**
- [x] Validation : manquantes, doublons, plages, CRS (voir rapport qualité).
- [x] Structure : tables tidy, clés, jointures (voir préparation).
- [x] Documentation : dictionnaire des variables et README.

## 6. Volumétrie (état à la rédaction)
- Cible visée : 50 000 à 100 000 annonces (cahier des charges).
- Collecte terminée : **50 023 lignes** en 252 lots (48 416 `id_annonce` uniques), checkpoint page 1456 — voir la bannière V2.
- En cas d'obstacle (réseau / anti-bot / délai), le maximum réel collecté sera conservé et l'écart journalisé avec ses causes réelles.
