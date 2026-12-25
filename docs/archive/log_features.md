> **DOCUMENT ARCHIVÉ — OBSOLÈTE (V1/V2, décembre 2026).** Conservé pour traçabilité uniquement. Les chiffres de référence sont ceux de la version V3.1 du 17/12/2026 : voir `docs/rapport.md` et les rapports de phase V3 dans `docs/`.

# Feature Log (journal des features)

**Projet :** Estimation des prix des voitures d'occasion au Maroc (Avito)  
**Méthodologie :** Chap. 4 du cours (Data Preparation — Axis 3.2 : "Est-ce que la nouvelle feature vaut le coup ?"), Pr. Abdelhamid Fadel — EHTP  
**Statut :** Mis à jour à chaque nouvelle feature  
**Date :** décembre 2026

---

## Règle (chap. 4)
Une feature est conservée si elle est :
- **Pertinente** : liée à la cible, mesurée sur les données d'entraînement uniquement,
- **Stable** : même comportement sur les périodes et sous-ensembles, faible taux de manquantes,
- **Interprétable** : unité, signe et sens expliqués dans le dictionnaire (ci-dessus).

Chaque feature garde : nom, formule, raison, résultat du test, décision (conservée / abandonnée).

---

## Journal des features

| Feature | Formule / construction | Raison | Résultat (test) | Décision |
|---|---|---|---|---|
| `age_vehicule` | `année_courante − année` | Les véhicules plus anciens valent moins cher | Pertinent (corrélation avec le prix) | ✅ Conservée |
| `km_par_an` | `kilométrage / age_vehicule` | Usure annuelle, plus fine que le kilométrage brut | Pertinent | ✅ Conservée |
| `prix_10k` | `prix_mad / 10 000` | Stabilité numérique (V1) | **Supprimée en V2** : copie de la cible, confusion possible cible/feature | ❌ Abandonnée (V2) |
| `modele_norm` | 1ᵉʳ token de `modele` | Signal modèle sans exploser les modalités (regroupement < 50) | CV 3 plis train seul : MAE 63 029 → 60 936, R² 0,239 → 0,247 | ✅ Conservée (V2) |
| `marque_code`, `énergie_code`, `boite_vitesses_code`, `région_code` | Encodage catégorie → entier | Nécessaire pour les modèles sklearn | Nécessaire (encodage) | ✅ Conservée |
| `région` (mapping ville → région) | Jointure ville → 12 régions du Maroc | Dimension géographique pour la carte choroplèthe et le modèle | Pertinent (spatial) | ✅ Conservée |
| « Inconnu » (imputation constante) | Catégorie explicite pour marque/région/énergie manquantes | Ne pas supprimer les lignes (22 % de marques inconnues) ; le pipeline traite la manquante comme une modalité | Couverture région V2 : 99,5 % | ✅ Conservée (V2) |

## Features envisagées mais non retenues (à ce stade)
| Feature | Raison du non-retrait |
|---|---|
| Puissance fiscale (CV) | Pas toujours extraite fiablement du sujet Avito ; à réévaluer sur le jeu complet |
| État du véhicule | Texte libre peu structuré dans le sujet ; difficile à fiabiliser |
| Coordonnées GPS | Non collectées (respect Law 09-08 / minimisation) ; ville → région suffit |
| Date de l'annonce (absolue) | Donnée relative ("il y a X heures") non fiable |

## Règles de construction respectées (chap. 4)
- [x] Zéro guard : pas de division par zéro (`age_vehicule` remplacé par 1 si 0).
- [x] Fenêtres passées uniquement : pas de fuite temporelle (pas de look-ahead).
- [x] Même calcul à l'entraînement et à l'inférence (application Streamlit réapplique les mêmes formules).
- [x] Pas de variable cible utilisée comme feature.
