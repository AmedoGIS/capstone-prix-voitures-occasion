# Rapport de description des données — V4.0 (25/12/2026)

> **Mise à jour V4.0 :** 63 marques (16,6 % manquantes, 6 003 lignes) ; `modele_norm` 1 336 modalités (6 496 manquantes). Les autres comptes sont inchangés.

Jeu : `data/processed/voitures_propres.csv` — **36 258 lignes × 18 colonnes** (sortie de `scripts/preprocessing/prepare_data.py`, comptes dans `reports/preparation_rapport.json`).
Source brute : 50 023 lignes / 252 lots → 48 416 annonces uniques (`docs/rapport_collecte.md`).

## Colonnes

| Colonne | Type | Description | Manquants |
|---|---|---|---:|
| `id_annonce` | entier | Identifiant unique Avito (dédoublonné) | 0 |
| `sujet` | texte | Titre de l'annonce, **téléphones masqués** | 0 |
| `marque` | catégorie | Constructeur normalisé (63 modalités, préfixes de listing/vendeurs retirés en V4) | 6 003 (16,6 %) |
| `modele` | texte | Libellé modèle du sujet (source) | 1 210 |
| `modele_norm` | catégorie | Famille de modèle nettoyée (1 336 modalités, familles composées conservées) | 6 496 |
| `prix_mad` | entier | Prix affiché en MAD (**cible**) | 0 |
| `annee` | entier | Année de 1ʳᵉ mise en circulation | 107 |
| `kilometrage` | entier | Kilométrage (km) | 301 (0,8 %) |
| `age_vehicule` | entier | `2026 − annee` (année de référence figée en config) | 107 |
| `km_par_an` | réel | `kilometrage / age_vehicule` ; NaN si âge ≤ 0 ou > 100 000 km/an | 902 |
| `boite_vitesses` | catégorie | Manuelle / Automatique | 68 (0,2 %) |
| `energie` | catégorie | Diesel, Essence, Hybride, Electrique, LPG | 40 (0,1 %) |
| `ville` | catégorie | Ville de l'annonce (263 villes) | 0 |
| `region` | catégorie | 12 régions + `Inconnu` (mapping ville → région) | 191 (0,53 %) |
| `city_id`, `area_id` | texte | Identifiants Avito | 0 (`city_id`), 11 406 (`area_id`) |
| `date_collecte` | horodatage | Date de collecte (UTC) | 0 |
| `lien` | texte | Chemin relatif de l'annonce Avito | 0 |

## Distributions clés

- **Prix** : min 5 000, médiane **149 000**, moyenne 192 927, p99 920 000, max 5 000 000 MAD ; asymétrie forte (skew 8,52) ; 932 annonces > 600 k MAD, 286 > 1 M.
- **Année** : 1990 à 2026 ; médianes par millésime : 2019 → 185 000, 2022 → 210 000, 2024 → 230 000 MAD.
- **Énergie** : Diesel 29 717 (médiane 153 000), Essence 5 346 (90 000), Hybride 1 024 (279 500), Electrique 117 (300 000), LPG 14 (91 000).
- **Boîte** : Manuelle 19 696 (115 000), Automatique 16 494 (225 000).
- **Marques** les plus fréquentes : Volkswagen 3 391, Renault 2 740, Dacia 2 313, Peugeot 2 227, Mercedes-Benz 2 124, Hyundai 1 964, Ford 1 396, Audi 1 275.
- **Modèles** (`modele_norm`) : Clio 1 090, Tiguan 937, Logan 929, Golf 817, Tucson 717, Range_Rover 713, 208 608, Duster 589, Sandero 568, Touareg 501.
- **Régions** : Casablanca-Settat 13 111 annonces (36,2 %), Rabat-Salé-Kénitra 6 488, Fès-Meknès 3 849, Tanger-Tétouan-Al Hoceïma 3 608, Marrakech-Safi 3 504, Souss-Massa 2 377, Oriental 1 244, Béni Mellal-Khénifra 1 017, Drâa-Tafilalet 346, Laâyoune-Sakia El Hamra 278, Guelmim-Oued Noun 152, Dakhla-Oued Ed-Dahab 93, Inconnu 191.

## Fiabilité

Jeu dérivé de la collecte réelle ; aucune valeur inventée ; aucune ligne supprimée sans comptage (voir `reports/preparation_rapport.json`). Limites : prix affiché ≠ prix de transaction, surreprésentation de Casablanca, 16,6 % de marques inconnues.
