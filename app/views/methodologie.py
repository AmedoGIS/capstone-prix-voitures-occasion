"""Page Méthodologie — CRISP-DM, stack technique, limites et livrables."""

import streamlit as st

from core.data import load_metadata
from core.figures import figures
from core.svg import img
from core.ui import callout, footer, page_header, section_header

meta = load_metadata()
F = figures()
ref_year = F["reference_year"]


def _fr(v, dec=1):
    return f"{v:.{dec}f}".replace(".", ",")


def _esp(v):
    return f"{v:,.0f}".replace(",", " ")


page_header(
    "Documentation du projet",
    "Méthodologie CRISP-DM et architecture technique",
    "Capstone Project Data Science / SIG — EHTP, 2ᵉ année GIS, Pr. Abdelhamid Fadil — "
    "Sujet n°1 : Plateforme d'estimation des prix des voitures d'occasion (Avito, Maroc).",
    icon="school",
)

steps = [
    ("1", "Compréhension du métier", "Objectif : estimer le prix affiché d'un véhicule en MAD et "
     "cartographier les disparités régionales. Variables du sujet retenues : marque, modèle, année, "
     "kilométrage, énergie, boîte, ville → région. Puissance fiscale et état non structurés dans la source, "
     "donc écartées et documentées.", "note_cadrage.md"),
    ("2", "Compréhension des données", f"Collecte réelle Avito (JSON __NEXT_DATA__) : {_esp(F['n_lignes_brutes'])} lignes en "
     f"{F['lots']} lots, {_esp(F['annonces_uniques'])} annonces uniques. Profilage, qualité, manquantes, "
     "outliers, fuites potentielles.", "rapport_collecte · rapport_qualite"),
    ("3", "Préparation des données", "Dédoublonnage, filtre prix, plages métier (config.yaml), marques validées "
     f"({F['marques']} modalités), ville → {F['regions']} régions ({_fr(F['region_manquante_pct'])} % manquant), "
     f"{F['villes_reference']} villes géocodées, features âge / km par an / "
     "modele_norm (extraction robuste). Aucune suppression silencieuse.", "prepare_data.py · log_features.md"),
    ("4", "Modélisation", f"{F['n_familles_cv']} candidats comparés (Baseline médiane, Ridge, RandomForest, "
     "HistGradientBoosting brut/log1p × carré/L1), CV groupée 5 plis dans le train seul, recherche aléatoire, "
     "hold-out scellé scoré une fois.", "train_models.py · metrics.csv"),
    ("5", "Évaluation", "MAE / RMSE / R² (échelle brute et log1p) à côté du baseline, importance par permutation, "
     "SHAP, résidus, intervalle 80 % conditionnel par bande de prix et métriques par segment.", "evaluate_v3.py · v3_evaluation.json"),
    ("6", "Déploiement", "Application Streamlit (routing st.navigation), design app.css, graphiques Plotly, "
     "cartes Leaflet + markercluster en iframes HTML, SVG data images, police Manrope, API FastAPI, Docker, "
     "tests pytest et tests visuels/flux via Chromium/CDP.", "app/ · api/ · scripts/testing/"),
]
timeline = "".join(
    f'<div class="fg-step"><span class="fg-step-num">{n}</span>'
    f'<div><p class="fg-step-title">{t}<span class="fg-step-tag">{tag}</span></p>'
    f'<p class="fg-step-text">{d}</p></div></div>'
    for n, t, d, tag in steps
)
section_header(
    "Démarche",
    "Les 6 phases CRISP-DM",
    "Chaque phase est tracée dans docs/ et reproductible par les scripts du dépôt.",
    icon="route",
)
st.markdown(f'<div class="fg-timeline">{timeline}</div>', unsafe_allow_html=True)

section_header(
    "Architecture",
    "Stack technique V4",
    "Ce qui fait fonctionner l'application de bout en bout, sans dépendance cachée.",
    icon="cpu",
)
stack = [
    ("map", "Streamlit · routing", "Navigation multi-pages native via <code>st.navigation</code> et "
     "<code>st.Page</code> (7 pages, URL propres : /, /estimation, /carte-regionale, "
     "/points-de-vente, /modele, /donnees, /methodologie)."),
    ("sparkles", "Design system app.css", "Variables CSS (couleurs, rayons, transitions), typographie, "
     "composants (cartes, KPI, encadrés, résultat), grille responsive et habillage complet des widgets Streamlit."),
    ("chart", "Plotly", "Historique des prix par millésime (bande interquartile), positionnement du prix, "
     "comparaison des modèles, importance des variables, résidus, distributions, corrélations."),
    ("store", "Leaflet + Leaflet.markercluster", "Deux cartes dans des composants iframe HTML "
     "(<code>st.iframe</code>) : choroplèthe des 12 régions et carte des points de vente "
     "clusterisée. Bibliothèques embarquées dans <code>app/vendor/leaflet</code>."),
    ("shield", "SVG personnalisés", "Icônes et illustration héro dessinées pour le projet et embarquées "
     "comme images <code>data:image/svg+xml;base64,…</code> (aucun fichier image externe)."),
    ("info", "Manrope · Google Fonts", "Police chargée via <code>@import</code> Google Fonts dans "
     "<code>app/app.css</code> (graisses 400 à 800), avec JetBrains Mono pour les chiffres."),
    ("target", "Chromium/CDP", "Tests visuels et de flux automatisés : lancement headless du navigateur "
     "Chromium avec port de débogage distant, screenshots desktop/mobile et vérification des cartes et du "
     "parcours d'estimation (<code>scripts/testing/cdp_visual_test.py</code>)."),
    ("database", "API · Docker · tests", "FastAPI (/health, /predict, /regions) + Dockerfile.api/.app, "
     "docker-compose ; pytest (données, préparation, modèle/gate, carte, API, géo, app)."),
]
panels = "".join(
    f'<div class="fg-panel"><p class="fg-panel-title">{img(icon, "", "fg-icon-sm")} {title}</p>'
    f'<p class="fg-panel-text">{text}</p></div>'
    for icon, title, text in stack
)
st.markdown(f'<div class="fg-grid-2">{panels}</div>', unsafe_allow_html=True)

section_header(
    "Transparence",
    "Limites, éthique et reproductibilité",
    "Ce que le projet ne prétend pas faire, et comment le rejouer à l'identique.",
    icon="shield",
)
callout(
    f"Prix affiché sur Avito ≠ prix de transaction réel. Le modèle explique {F['r2'] * 100:.0f} % de la variance "
    f"des prix en échelle brute (R² hold-out {_fr(F['r2'], 3)} ; R² en échelle log1p {_fr(F['r2_log'], 3)} ; "
    f"MAE {_esp(F['mae'])} MAD). La MAE représente {F['mae_pct_prix_median']:.0f} % du prix médian "
    f"({_esp(F['prix_median_mad'])} MAD) : l'outil donne un ordre de grandeur et un intervalle, pas une cotation "
    "officielle. Aucune donnée personnelle (nom, téléphone) n'est collectée ; les numéros présents dans "
    "certains titres d'annonces sont masqués à la préparation.",
    kind="warn", title="Limites",
)
callout(
    f"Biais géographique : Casablanca-Settat concentre {_fr(F['part_casablanca_pct'])} % des annonces, "
    f"le Sud est sous-couvert. Marque inconnue pour {_fr(F['marque_manquante_pct'])} % des annonces "
    f"(catégorie « Inconnu »). La collecte est un instantané du {F['date_collecte']} : l'« historique » des "
    "prix est un historique par millésime, pas une série temporelle.",
    kind="info", title="Biais connus",
)
st.markdown("**Rejouer le pipeline depuis la racine du projet :**")
st.code(
    "python scripts/preprocessing/prepare_data.py\n"
    "python scripts/geospatial/build_city_reference.py\n"
    "python scripts/preprocessing/build_dataset_summary.py\n"
    "python scripts/preprocessing/build_api_aggregates.py\n"
    "python scripts/modeling/train_models.py\n"
    "python scripts/modeling/evaluate_v3.py\n"
    "python scripts/pipeline_local.py --verifier   # enchaîne tout + tests\n"
    "pytest -q\n"
    "streamlit run app/app.py   # http://localhost:8501\n"
    "uvicorn api.main:app --port 8000   # http://localhost:8000/docs\n"
    "python scripts/testing/cdp_visual_test.py   # tests visuels Chromium/CDP",
    language="bash",
)
callout(
    "Le scraping n'est pas rejoué dans ce pipeline : il exige le réseau et un site tiers ; "
    "les lots bruts existants (data/raw) servent d'entrée reproductible.",
    kind="info", title="Collecte",
)

callout(
    f"Modèle livré : <strong>{F['model_name']}</strong> · "
    f"cible {'log1p' if F['target_transform'] == 'log1p' else 'brute'} · perte {F['loss'] or 'carré'} · "
    f"versions d'entraînement : {', '.join(f'{k} {v}' for k, v in (meta.get('versions') or {}).items())} · "
    f"graine fixée (42) · année de référence figée ({ref_year}) · configuration dans config.yaml, aucun secret dans le dépôt.",
    kind="ok", title="Reproductibilité", text_html=True,
)
footer()
