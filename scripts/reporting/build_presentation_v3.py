"""Génère la présentation de soutenance V3 à partir du modèle V2 (même mise en page).

Le fichier V2 (`Presentation_Estimation_Prix_V2.pptx`) n'est pas modifié : le script
copie le fichier puis remplace les textes des 8 diapositives par les contenus V3
(chiffres alignés sur models/v3_evaluation.json et model_metadata.json, 107 tests pytest).

Lancement depuis la racine : python scripts/reporting/build_presentation_v3.py
"""

from __future__ import annotations

import copy
from pathlib import Path

from pptx import Presentation

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "Presentation_Estimation_Prix_V2.pptx"
DST = ROOT / "Presentation_Estimation_Prix_V3.pptx"

SLIDES: list[tuple[str, list[str]]] = [
    ("Plateforme d'estimation des prix des voitures d'occasion — V3.1", [
        "Capstone Project Data Science / SIG — EHTP, 2ᵉ année GIS (Pr. Abdelhamid Fadil) — Sujet n°1",
        "Prédiction du prix (MAD) par scraping des annonces Avito + carte régionale",
        "Démarche CRISP-DM, chapitres 1 à 6 du cours",
        "V3.1 : modèle log1p + L1, split groupé, intervalle 80 % par bande de prix, 140 villes géocodées",
        "[Noms de l'équipe à compléter] — Dépôt Teams : fadil@ehtp.ac.ma avant le 12/12/2026",
    ]),
    ("1. Problème métier", [
        "Marché de l'occasion opaque : aucune cotation publique fiable",
        "Objectif : estimer le prix affiché d'un véhicule (marque, modèle, année, km, énergie, boîte, région)",
        "Cible : prix_mad (MAD) — régression supervisée + intervalle de prédiction 80 %",
        "Composante géospatiale : carte choroplèthe des 12 régions + carte des points de vente (villes)",
        "Livrables capstone : rapport, jeu structuré, application déployée, soutenance",
    ]),
    ("2. Données & collecte (Phase 2)", [
        "Scraping Avito (JSON __NEXT_DATA__) : script paramétré par config.yaml, journal scrape.log, 3 tentatives avec backoff",
        "User-Agent identifiant le script ; dédoublonnage par id_annonce à chaque lot ; checkpoint idempotent",
        "50 023 lignes collectées en 252 lots → 48 416 annonces uniques (1 607 re-collectes)",
        "11 214 annonces uniques sans prix (23,2 %) analysées (manque lié à la ville, pas au hasard)",
        "36 258 annonces structurées × 18 colonnes ; téléphones masqués (0 restant)",
    ]),
    ("3. Préparation (Phase 3)", [
        "Chaque étape comptée dans reports/preparation_rapport.json (aucune suppression silencieuse)",
        "plages métier prix [5 k ; 5 M] MAD et année [1990 ; 2027] ; km > 500 000 → NaN ; km/an invalide → NaN",
        "marque validée (62 modalités) ; modele_norm nettoyé (1 263 modalités, familles composées conservées)",
        "V3.1 : référentiel de 140 villes géocodées (99,4 % des annonces) ; le reste agrégé par région",
        "Features : annee, kilometrage, age_vehicule, km_par_an, marque, modele_norm, energie, boite_vitesses, region",
    ]),
    ("4. Modélisation (Phase 4) — protocole ch. 5", [
        "Split groupé 80/20 d'abord (quasi-doublons séparés : 0 groupe partagé) : 28 998 train / 7 260 hold-out",
        "CV GroupKFold 5 plis dans le train seul ; recherche aléatoire 8 tirages (CV 3 plis) ; hold-out scoré une fois",
        "CV train (MAE) : Baseline 98 708 · Ridge 68 920 · RandomForest 58 974 · HGB carré brut 59 914",
        "CV train : HGB carré log1p 49 487 · HGB L1 brut 48 318 · HGB L1 log1p 47 979 (R² 0,234) — retenu",
        "Hold-out scellé (7 260 annonces) : MAE 44 647 MAD · RMSE 177 140 · R² 0,281 · R² log 0,625",
    ]),
    ("5. Évaluation (Phase 5)", [
        "Hold-out : MAE 44 647 MAD, RMSE 177 140, R² 0,281 (baseline : 97 016 MAD) ; R² log 0,625",
        "MAE par bande de prix réel : 20 675 (< 100 k) · 15 740 (100–200 k) · 33 349 (200–350 k) · 105 979 (350–600 k) · 662 366 (> 600 k)",
        "Intervalle 80 % par bande de prix prédite (résidus out-of-fold du train) : couverture hold-out 80,9 %",
        "Couverture par bande : 80,6 / 80,5 / 80,8 / 83,4 / 97,9 % ; 71 segments évalués",
        "Interprétation : importance par permutation (année > marque > boîte) + SHAP ; MAE ≈ 30 % du prix médian",
    ]),
    ("6. Déploiement (Phase 6, ch. 6) — application V3.1", [
        "Streamlit : 7 pages (routing st.navigation) — Accueil, Estimation, Carte régionale, Points de vente, Modèle, Données, Méthodologie",
        "App autonome (artefacts dans app/, synchronisés) ; graphiques Plotly ; cartes Leaflet + markercluster via st.iframe",
        "Estimation : prix + intervalle 80 % de la bande + couverture affichée + SHAP local + comparables réels",
        "API FastAPI 3.1 : /health, /predict (validation Literal, intervalle), /regions (agrégats, 404) ; Docker api/app (images 3.1)",
        "Tests : 107 pytest (données, scraper, modèle, calibration, API, sync copies, AppTest 7 pages) + CDP",
    ]),
    ("7. Limites & conclusion", [
        "Biais Avito (offres, pas transactions), Casablanca 36,2 %, marque inconnue 22,3 %, queue droite > 600 k difficile",
        "Résultat : plateforme complète et reproductible (python scripts/run_all.py ; config.yaml ; versions figées)",
        "V3.1 : MAE −24,7 % vs V3.0, intervalle 80 % conditionnel, téléphones masqués, 140 villes géocodées",
        "Reste à faire (équipe) : push GitHub, déploiement Streamlit Cloud + URL, noms d'équipe, envoi Teams",
    ]),
]


def set_paragraphs(text_frame, lines: list[str]) -> None:
    """Remplace les paragraphes en conservant la mise en forme du premier paragraphe."""
    txBody = text_frame._txBody
    paras = txBody.findall("{http://schemas.openxmlformats.org/drawingml/2006/main}p")
    template = copy.deepcopy(paras[0])
    for p in paras:
        txBody.remove(p)
    for line in lines:
        p = copy.deepcopy(template)
        runs = p.findall("{http://schemas.openxmlformats.org/drawingml/2006/main}r")
        for extra in runs[1:]:
            p.remove(extra)
        runs[0].find("{http://schemas.openxmlformats.org/drawingml/2006/main}t").text = line
        txBody.append(p)


def main() -> None:
    prs = Presentation(SRC)
    assert len(prs.slides) == len(SLIDES), f"{len(prs.slides)} diapositives dans {SRC.name}"
    for slide, (title, body) in zip(prs.slides, SLIDES):
        shapes = [s for s in slide.shapes if s.has_text_frame]
        set_paragraphs(shapes[0].text_frame, [title])
        set_paragraphs(shapes[1].text_frame, body)
    prs.save(DST)
    print(f"Présentation V3 générée : {DST} ({len(prs.slides)} diapositives)")


if __name__ == "__main__":
    main()
