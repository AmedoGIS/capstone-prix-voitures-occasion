# Rapport de qualité des données — V4.0 (25/12/2026)

Contrôles sur `data/processed/voitures_propres.csv` (36 258 × 18). Comptes de nettoyage : `reports/preparation_rapport.json`. Tests automatiques : `tests/test_data.py`, `tests/test_preparation.py`.

| Dimension | Contrôle | Résultat |
|---|---|---|
| Complétude | `prix_mad` | 100 % (filtre) |
| Complétude | `annee` | 99,7 % (107 manquantes conservées, imputées dans le pipeline) |
| Complétude | `marque` | 83,4 % — 6 003 « Inconnu » (16,6 %) |
| Complétude | `region` | 99,5 % — 191 « Inconnu » (0,53 %) |
| Complétude | `modele_norm` | 82,1 % — 6 496 « Inconnu » (1 336 modalités) |
| Validité | `prix_mad` ∈ [5 000 ; 5 000 000] | 100 % (plages métier appliquées) |
| Validité | `annee` ∈ [1990 ; 2027] | 100 % |
| Validité | `kilometrage` ≥ 0 | 100 % ; 239 km > 500 000 mis à NaN (imputés) |
| Validité | `km_par_an` | NaN si âge ≤ 0 (507) ou > 100 000 km/an (29) ; 902 NaN au total |
| Exactitude | `id_annonce` unique | 100 % (dédoublonné : −1 607 lignes) |
| Cohérence | `age_vehicule = 2026 − annee` | 100 % (année de référence figée en config) |
| Cohérence | `ville` → `region` | 100 % des régions renseignées sont cohérentes ; Es-Semara → Laâyoune-Sakia El Hamra, Assa → Guelmim-Oued Noun |
| Confidentialité | numéros de téléphone dans `sujet` | **0** restant (151 lignes masquées, test automatique) |
| Doublons | quasi-doublons (sujet, prix, année, km, ville) | Identifiés (652 groupes, 1 394 lignes en V3.0) et **séparés entre train et hold-out** par le split groupé (0 groupe partagé, 28 411 / 7 103 groupes) |
| Aberrations | valeurs extrêmes de prix | Conservées si dans la plage métier 5 k–5 M MAD ; l'effet de la queue droite est traité par `log1p` + L1 + métriques par bande (pas de winsorisation arbitraire) ; liste des prix suspects non supprimés |

**Rapport de préparation** (`reports/preparation_rapport.json`) : chaque étape journalise `avant`, `apres`, `exclues`, `lignes_modifiees` — aucune suppression silencieuse. Qualité finale persistée : `marque_manquante: 8094`, `region_manquante: 191`, `modele_norm_modalites: 1263`, `telephones_restants: 0`.

**Limites.** Jeu déclaratif (annonces) ; taux de marques inconnues élevé faute d'information dans le sujet ; les dates d'annonce relatives ne permettent pas de contrôle temporel.
