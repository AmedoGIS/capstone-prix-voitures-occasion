# Rapport d'exploration des données — V4.0 (25/12/2026)

> **Mise à jour V4.0 :** CV MAE 45 865 (vs 47 979), hold-out MAE 43 308 / R² 0,286 / R² log 0,630 ; `modele_norm` 1 336 modalités ; 16,6 % de marques inconnues.

Jeu : `data/processed/voitures_propres.csv` (36 258 × 18). Exploration reproductible dans l'application (page **Données** : distributions, corrélations, boxplots) et via `reports/`.

## Relations avec la cible `prix_mad`

Corrélations de Spearman avec `prix_mad` :

| Variable | ρ |
|---|---:|
| `annee` | +0,662 |
| `age_vehicule` | −0,662 (colinéaire de `annee` : même information, signe opposé) |
| `km_par_an` | +0,377 (les véhicules récents, plus chers, roulent plus par an) |
| `kilometrage` | −0,231 |

- **Année** : relation forte et monotone ; médiane 185 000 MAD pour 2019, 230 000 pour 2024.
- **Énergie** : Hybride (279 500 MAD) et Electrique (300 000) valent nettement plus que Diesel (153 000) et Essence (90 000).
- **Boîte** : Automatique 225 000 MAD vs Manuelle 115 000.
- **Kilométrage** : relation négative modérée, moins forte que l'année.
- **Région** : gradient Nord/Centre (Casablanca-Settat 160 000, Tanger 155 000, Rabat 148 000) → Sud (Dakhla 93 000, Guelmim 76 500) ; effet régional faible dans le modèle une fois l'année, la marque et la boîte prises en compte (importance par permutation 0,003).

## Enseignements pour la modélisation

1. **Cible très asymétrique** (skew 8,52, queue droite > 600 k MAD) → cible `log1p` et perte L1 retenues en CV (MAE CV 45 865 vs 58 798 sans log).
2. **`age_vehicule` redondante** avec `annee` (colinéarité) : conservée mais à interpréter avec prudence (importance par permutation masquée par la colinéarité).
3. **`ville` non retenue** comme feature (pas de gain en CV, testé dans `audit/_exec/exp_model2_out.txt`) ; `region` conservée pour la carte et le modèle.
4. **`modele_norm` bruité en V3.0** → nettoyage du parsing (1 336 modalités en V4, plus de tokens génériques isolés).
5. **Quasi-doublons** fréquents (même sujet, prix, année, km, ville) → split groupé obligatoire (0 groupe partagé train/hold-out).

## Qualité et limites

- 16,6 % de marques inconnues (catégorie « Inconnu »), 0,53 % de régions inconnues, 902 `km_par_an` manquants (imputés dans le pipeline).
- Les métriques honnêtes sont dans `docs/rapport.md` §5 : R² 0,286 global, R² log 0,630, MAE 43 308 MAD ; lecture par bande de prix indispensable.
