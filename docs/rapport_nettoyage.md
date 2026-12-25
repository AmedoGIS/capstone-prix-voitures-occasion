# Rapport de nettoyage et préparation — V4.0 (25/12/2026)

> **Mise à jour V4.0 :** extraction marque/modèle renforcée (préfixes de listing/vendeurs/emoji) → 63 marques, 16,6 % d'inconnues ; `modele_norm` 1 336 modalités. Comptes de lignes inchangés (36 258 × 18).

Script : `scripts/preprocessing/prepare_data.py` (seuils lus dans `config.yaml` → `business_rules`).
Journal machine : `reports/preparation_rapport.json` (généré à chaque exécution — `avant`, `apres`, `exclues`, `lignes_modifiees`).

## Étapes et pertes (exécution du 17/12/2026)

| # | Étape | Avant | Après | Exclues | Lignes modifiées |
|---|---|---:|---:|---:|---:|
| 1 | Masquage des téléphones (regex `+212`/`0[5-7]…`) | 50 023 | 50 023 | 0 | 151 |
| 2 | Dédoublonnage `id_annonce` | 50 023 | 48 416 | 1 607 | — |
| 3 | Prix requis (cible non imputable) | 48 416 | 37 202 | 11 214 | — |
| 4 | Plage prix [5 000 ; 5 000 000] | 37 202 | 36 693 | 509 (389 < min, 120 > max) | — |
| 5 | Plage année [1990 ; 2027] | 36 693 | 36 258 | 435 | — |
| 6 | Kilométrage négatif | 36 258 | 36 258 | 0 | — |
| 7 | Kilométrage > 500 000 → NaN | 36 258 | 36 258 | 0 | 239 |
| 8 | `km_par_an` invalide → NaN (âge ≤ 0 : 507 ; > 100 000 km/an : 29) | 36 258 | 36 258 | 0 | 536 |

**Résultat : 36 258 lignes × 18 colonnes.** Les manquantes ne sont pas supprimées : elles sont traitées dans le pipeline de modélisation (médiane pour le numérique, catégorie « Inconnu » pour les catégorielles), ajusté sur le train seul.

## Transformations de features

- `marque` : extraction + validation contre les constructeurs connus, marques composées (Land Rover, Range Rover, Alfa Romeo) et variantes normalisées (Mercedes → Mercedes-Benz, Bmw → BMW, VW → Volkswagen) ; repli marque←modèle non ambigu (Clio → Renault). 63 modalités (V4 : préfixes de listing/vendeurs/emoji retirés).
- `modele_norm` : premier token significatif du modèle (retrait marque, ville, année, mots génériques ; familles composées conservées : Classe C, Série 5, Range Rover). 1 336 modalités, 6 496 « Inconnu ».
- `age_vehicule = reference_year − annee` (reference_year = 2026 figé dans `config.yaml`).
- `km_par_an = kilometrage / age_vehicule` ; NaN si âge ≤ 0 ou > 100 000 (règle partagée avec l'inférence via `core.domain`).
- `region` : mapping ville → 12 régions ; Es-Semara → Laâyoune-Sakia El Hamra, Assa → Guelmim-Oued Noun (audit E2).
- Colonnes supprimées depuis la V1 : `prix_10k` (copie de la cible), `*_code` (encodage fait dans le pipeline).

## Contrôles après nettoyage

- 0 téléphone restant (`telephones_restants: 0`), `region` manquante 191 (0,53 %), `marque` manquante 6 003 (16,6 %).
- Oeuvres de préparation copiées dans `app/data/voitures_propres.csv` (même sha256, test `tests/test_sync.py`).
- Fichiers de comparaison/audit : `audit/_exec/prepare_run.txt` (sortie console), `audit/AUDIT.md` (constats C1–C7).

## Limites

Le prix reste déclaratif (prix affiché) ; aucune règle de winsorisation n'est appliquée dans la plage métier (la queue droite est gérée par la transformation `log1p` et les métriques par bande) ; les 11 214 annonces sans prix sont exclues et analysées dans `docs/rapport_collecte.md` §3.
