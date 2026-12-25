# Inventaire des variables — V4.0 (25/12/2026)

Jeu : `data/processed/voitures_propres.csv` — 36 258 lignes × 18 colonnes.

| Variable | Rôle | Type | Source / formule | Manquants | Utilisée comme feature ? |
|---|---|---|---|---|---:|---|
| `id_annonce` | identifiant | entier | Avito (`listId`) | 0 | non |
| `sujet` | texte | texte | Avito (téléphones masqués) | 0 | non (source de `marque`, `modele`, `modele_norm`) |
| `marque` | feature catégorielle | catégorie (63) | extraite du sujet, normalisée (préfixes de listing/vendeurs retirés en V4) | 16,6 % → « Inconnu » | **oui** |
| `modele` | texte | texte | extrait du sujet | 3,3 % | non (source de `modele_norm`) |
| `modele_norm` | feature catégorielle | catégorie (1 336) | famille de modèle nettoyée (recherche repositionnée après la marque) | 17,9 % → « Inconnu » | **oui** |
| `prix_mad` | **cible** | entier (MAD) | Avito (`price.value`) | 0 | cible (modélisée en `log1p`) |
| `annee` | feature numérique | entier | Avito (`regdate`) | 0,3 % → médiane train | **oui** |
| `kilometrage` | feature numérique | entier (km) | Avito (`mileage_exact`) | 0,3 % → médiane train | **oui** |
| `age_vehicule` | feature numérique | entier | `2026 − annee` | 0,3 % | **oui** (colinéaire d'`annee`) |
| `km_par_an` | feature numérique | réel | `kilometrage / age_vehicule` ; NaN si âge ≤ 0 ou > 100 000 (même règle à l'inférence via `core.domain`) | 2,5 % | **oui** |
| `boite_vitesses` | feature catégorielle | catégorie (2) | Avito (`bv`) | 0 % | **oui** |
| `energie` | feature catégorielle | catégorie (5) | Avito (`fuel`) | 0 % | **oui** |
| `ville` | descriptif / carte | catégorie (263) | Avito (`location`) | 0 % | non (pas de gain CV) |
| `region` | feature catégorielle + carte | catégorie (12 + Inconnu) | mapping `ville` → région | 0,53 % → « Inconnu » | **oui** (importance faible) |
| `city_id`, `area_id` | identifiants | texte | Avito | 0 | non |
| `date_collecte` | horodatage | ISO UTC | date de collecte | 0 | non |
| `lien` | lien | texte | chemin relatif Avito | 0 | non |

**Cible :** `prix_mad` (MAD). **Features du modèle (9)** : `annee`, `kilometrage`, `age_vehicule`, `km_par_an`, `marque`, `modele_norm`, `energie`, `boite_vitesses`, `region`.

**Variables du sujet capstone non retenues** : puissance fiscale et état — absentes des champs structurés Avito, non fiabilisées dans le texte libre (voir `docs/note_cadrage.md` §4).

**Colonnes retirées depuis la V1 :** `prix_10k`, `*_code`, `date_annonce` (relatif, inexploitable). Voir `docs/archive/inventaire_variables.md` pour l'historique.
