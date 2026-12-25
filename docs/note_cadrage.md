# Note de cadrage — Plateforme d'estimation des prix des voitures d'occasion

## 1. Contexte
Projet réalisé dans le cadre du cours de Data Science / SIG (EHTP — Pr. Abdelhamid Fadil).
Sujet n°1 : estimation du prix des véhicules d'occasion à partir d'annonces publiques Avito, avec enrichissement géographique (régions du Maroc) et déploiement d'une application web interactive intégrant une carte choroplèthe régionale.

## 2. Problématique
Comment estimer, de façon automatisée et interprétable, le prix de vente d'une voiture d'occasion au Maroc à partir de ses caractéristiques (marque, modèle, année, kilométrage, énergie, boîte de vitesses, puissance fiscale, ville, état) et de sa localisation régionale ?

## 3. Cible (Target)
- `prix` : prix du véhicule en MAD (dirhams marocains).
- Variable numérique continue, à prédire (régression).

## 4. Variables d'entrée (features)
| Variable | Type | Description |
|---|---|---|
| marque | catégorielle | Constructeur du véhicule |
| modèle | catégorielle | Modèle / version |
| année | numérique | Année de première mise en circulation |
| kilometrage | numérique | Kilométrage (km) |
| energie | catégorielle | Essence, Diesel, Électrique, Hybride, GPL |
| boite_vitesses | catégorielle | Manuelle, Automatique |
| puissance fiscale | numérique | **Non retenue en V2** : absente des champs structurés Avito, non fiabilisée (voir §6) |
| ville | catégorielle | Ville de l'annonce |
| region | catégorielle (enrichie) | Région du Maroc rattachée à la ville |
| etat | catégorielle | Neuf / Occasion en bon état / À rénover |
| source | textuelle | URL de l'annonce Avito |
| date_collecte | datetime | Date/heure de scraping |

## 5. Cas d'usage
- Estimation instantanée du prix d'un véhicule via formulaire web.
- Visualisation du prix médian (ou écart au prix national) par région du Maroc sur carte choroplèthe.
- Aide à la décision pour acheteurs et vendeurs sur le marché de l'occasion au Maroc.

## 5bis. Décision V2 sur les variables du sujet

Le capstone précise que les variables listées sont « à titre indicatif ». Puissance fiscale et état **ne sont pas extraits** : le scraper n'expose que des champs structurés (prix, année, km, énergie, boîte, ville) et le titre ; ni la puissance ni l'état n'y figurent de façon structurée. Les introduire aurait créé des variables > 80 % manquantes. En contrepartie, `modele_norm` (1ᵉʳ token du modèle) a été testée et conservée (gain CV mesuré, voir `log_features.md`), et la région est enrichie pour 99,5 % des lignes.

## 6. Contraintes et hypothèses
- Données issues uniquement d'annonces Avito (pas de données synthétiques).
- Prix affiché ≠ prix de transaction réel (biais d'annonce).
- Couverture géographique dépendante des villes renseignées dans les annonces.
- Anti-bot Avito possible : collecte au maximum réel possible, journalisation de l'écart et des causes.
- Livrables : rapport, datasets structurés, scripts reproductibles, application web, trame de soutenance, checklist GitHub.
- Dépôt : Teams à `fadil@ehtp.ac.ma` avant le 12/12/2026.

## 7. Démarche
Cycle CRISP-DM en 6 phases (compréhension métier, compréhension données, préparation, modélisation, évaluation, déploiement).

## 8. Livrables attendus
1. Rapport complet (cadrage + phases CRISP-DM jusqu'au déploiement).
2. Datasets structurés et scripts reproductibles.
3. Application web interactive (estimation + carte choroplèthe régionale).
4. Guide/trame de soutenance 15 min + checklist dépôt GitHub.
