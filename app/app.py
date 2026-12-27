"""Point d'entrée V4 — Streamlit (routing st.navigation / st.Page).

Lancement : streamlit run app/app.py
Pages : Accueil (URL racine /), Estimation, Carte régionale, Points de vente,
Modèle & évaluation, Données, Méthodologie. Design : app.css (Manrope via Google Fonts).
Cartes : Leaflet + Leaflet.markercluster dans des iframes HTML (core/maps.py).
Graphiques : Plotly.
"""

import sys
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

import streamlit as st  # noqa: E402

from core.data import load_metadata  # noqa: E402
from core.ui import inject_css, sidebar_brand, sidebar_footer  # noqa: E402

st.set_page_config(
    page_title="AutoValue MA — Estimation des prix des voitures d'occasion",
    page_icon="🚗",
    layout="wide",
    initial_sidebar_state="auto",
)

inject_css()

with st.sidebar:
    sidebar_brand()

pages = [
    st.Page("views/accueil.py", title="Accueil", icon=":material/home:", default=True),
    st.Page("views/estimation.py", title="Estimation de prix", icon=":material/calculate:", url_path="estimation"),
    st.Page("views/carte_regionale.py", title="Carte régionale", icon=":material/map:", url_path="carte-regionale"),
    st.Page("views/carte_interactive.py", title="Points de vente", icon=":material/location_on:", url_path="points-de-vente"),
    st.Page("views/modele.py", title="Modèle & évaluation", icon=":material/insights:", url_path="modele"),
    st.Page("views/donnees.py", title="Données", icon=":material/table_chart:", url_path="donnees"),
    st.Page("views/methodologie.py", title="Méthodologie", icon=":material/school:", url_path="methodologie"),
]

nav = st.navigation(pages, position="sidebar", expanded=True)
nav.run()

with st.sidebar:
    sidebar_footer(load_metadata())
