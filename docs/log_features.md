# Journal des features — V4.0 (25/12/2026)

Règle (chap. 4) : une feature est conservée si elle est pertinente, stable, interprétable et testée sur le train seul (CV groupée). Chaque entrée indique formule, résultat du test et décision.

| Feature | Formule / construction | Résultat du test | Décision |
|---|---|---|---|
| `annee` | année de 1ʳᵉ mise en circulation | ρ Spearman +0,662 avec le prix ; importance par permutation **0,216** (1ʳᵉ) | ✅ conservée |
| `marque` | constructeur normalisé (63 modalités ; préfixes de listing/vendeurs retirés en V4) | importance **0,109** (2ᵉ ; 0,094 en V3.1) | ✅ conservée |
| `boite_vitesses` | Manuelle / Automatique | importance 0,089 ; médiane Auto 225 k vs Manuelle 115 k | ✅ conservée |
| `modele_norm` | famille de modèle nettoyée (1 336 modalités) | importance 0,049 ; recherche repositionnée après la marque | ✅ conservée |
| `kilometrage` | km | ρ −0,231 ; importance 0,015 | ✅ conservée |
| `energie` | Diesel/Essence/Hybride/Electrique/LPG | importance 0,009 ; Hybride 279,5 k, Electrique 300 k | ✅ conservée |
| `age_vehicule` | `2026 − annee` | importance 0,011 (colinéaire d'`annee`) | ✅ conservée, non présentée comme prédicteur fort (audit D4) |
| `region` | mapping ville → 12 régions | importance 0,002 (faible effet propre) ; utilisée surtout pour la carte | ✅ conservée pour la carte, pas présentée comme prédicteur fort |
| `km_par_an` | `kilometrage / age_vehicule` ; NaN si âge ≤ 0 ou > 100 000 km/an | importance 0,001 ; **V4** : même règle à l'entraînement et à l'inférence (`core.domain`) | ✅ conservée |
| `ville` | ville d'annonce | Testée en CV (audit D4) : +`ville` → MAE 59 941 vs 59 322, R² 0,240 vs 0,248 (pas de gain) | ❌ non retenue comme feature (sert à la carte) |
| `prix_10k` | `prix / 10 000` | Copie de la cible | ❌ supprimée (V1) |
| `*_code` | encodage entier | Remplacé par le pipeline (one-hot) | ❌ supprimées (V1) |
| `date_annonce` | texte relatif « il y a 1 heure » | Inexploitable comme feature temporelle | ❌ non écrite par le scraper (audit B4), absente du jeu |

**Cible.** `prix_mad` modélisée en **`log1p(prix_mad)`** (prédiction inversée par `expm1`), perte **L1** (`absolute_error`). Comparaison CV groupée 5 plis (train seul) :

| Modèle | MAE CV | RMSE CV | R² CV |
|---|---:|---:|---:|
| HistGradientBoosting (carré, brut) | 58 798 | 184 139 | 0,265 |
| HistGradientBoosting (carré, log1p) | 48 314 | 185 390 | 0,256 |
| HistGradientBoosting (L1, brut) | 46 042 | 186 247 | 0,249 |
| **HistGradientBoosting (L1, log1p)** | **45 865** | **186 073** | **0,250** |

Décision : cible `log1p` + L1 retenues (sélection sur la MAE). Hold-out V4 : MAE 43 308, RMSE 176 513, R² 0,286, R² log 0,630. Détail : `models/metrics.csv`, `models/model_metadata.json`.

**Importance par permutation (hold-out, variables brutes)** : `annee` 0,216 > `marque` 0,109 > `boite_vitesses` 0,089 > `modele_norm` 0,049 > `kilometrage` 0,015 > `age_vehicule` 0,011 > `energie` 0,009 > `region` 0,002 > `km_par_an` 0,001. SHAP global : `reports/shap_importance.png` (statut `ok`).
