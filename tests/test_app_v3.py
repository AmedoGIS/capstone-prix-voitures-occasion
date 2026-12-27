"""Tests de l'application Streamlit V3 (routing st.navigation, 7 pages, parcours d'estimation).

Exécutés sans navigateur via streamlit.testing.v1.AppTest : chaque page doit
s'afficher sans exception, et le parcours « Estimation » doit produire une carte
de résultat (prix + intervalle 80 %).
"""

import html
import sys
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest
from streamlit.util import calc_hash

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "app" / "app.py"
sys.path.insert(0, str(ROOT / "app"))

# (script, url_path déclaré dans st.Page, marqueur attendu dans le HTML rendu)
PAGES = [
    ("views/accueil.py", "", "fg-hero"),
    ("views/estimation.py", "estimation", "Estimer le prix d'un véhicule"),
    ("views/carte_regionale.py", "carte-regionale", "Carte choroplèthe du prix médian par région"),
    ("views/carte_interactive.py", "points-de-vente", "Carte des points de vente"),
    ("views/modele.py", "modele", "Modèle, protocole et interprétation"),
    ("views/donnees.py", "donnees", "Jeu de données structuré et qualité"),
    ("views/methodologie.py", "methodologie", "Méthodologie CRISP-DM et architecture technique"),
]


def _md(at) -> str:
    return html.unescape("\n".join(m.value for m in at.markdown))


def goto(at, script: str, url_path: str) -> None:
    """Navigation AppTest vers une page st.Page (le hash de page est calc_hash(url_path))."""
    at.switch_page(script)
    at._page_hash = calc_hash(url_path)
    at.run()


@pytest.fixture(scope="module")
def at():
    app = AppTest.from_file(str(APP), default_timeout=240)
    app.run()
    return app


def test_accueil_sans_exception(at):
    assert not at.exception, [str(e.value) for e in at.exception]
    assert "fg-hero" in _md(at)
    assert "Estimez le prix d'une voiture d'occasion au" in _md(at)
    assert "Le marché en un coup d'œil" in _md(at)


@pytest.mark.parametrize("script,url_path,marker", PAGES[1:])
def test_pages_sans_exception(at, script, url_path, marker):
    goto(at, script, url_path)
    assert not at.exception, [str(e.value) for e in at.exception]
    assert marker in _md(at), f"Marqueur absent de {script}"


def test_parcours_estimation(at):
    goto(at, "views/estimation.py", "estimation")
    assert not at.exception, [str(e.value) for e in at.exception]
    at.button(key="btn_estimer").click().run()
    assert not at.exception, [str(e.value) for e in at.exception]
    md = _md(at)
    assert "Estimation du prix affiché" in md
    assert "Intervalle de prédiction 80 %" in md
    assert "Annonces comparables" in md
    assert not at.error, [str(e.value) for e in at.error]


def test_estimation_devise_euro(at):
    goto(at, "views/estimation.py", "estimation")
    at.radio(key="est_devise").set_value("EUR (approx.)").run()
    at.button(key="btn_estimer").click().run()
    assert not at.exception, [str(e.value) for e in at.exception]
    md = _md(at)
    assert "fg-result-unit" in md and "EUR" in md


def test_estimation_preset(at):
    goto(at, "views/estimation.py", "estimation")
    at.selectbox(key="est_preset").set_value(
        "Dacia Sandero 2020 · Diesel · Manuelle · Casablanca").run()
    assert not at.exception, [str(e.value) for e in at.exception]
    assert at.selectbox(key="est_marque").value == "Dacia"


def test_estimation_export_json(at):
    goto(at, "views/estimation.py", "estimation")
    at.button(key="btn_estimer").click().run()
    assert not at.exception, [str(e.value) for e in at.exception]
    exports = at.get("download_button")
    assert len(exports) == 1
    assert "Télécharger cette estimation" in exports[0].label


def test_carte_regionale_indicateurs(at):
    goto(at, "views/carte_regionale.py", "carte-regionale")
    for label in ["Écart au prix national (%)", "Nombre d'annonces", "Prix médian (MAD)"]:
        at.radio(key="cr_metrique").set_value(label).run()
        assert not at.exception, (label, [str(e.value) for e in at.exception])


def test_carte_regionale_filtre_marque(at):
    goto(at, "views/carte_regionale.py", "carte-regionale")
    at.selectbox(key="cr_marque").set_value("Dacia").run()
    assert not at.exception, [str(e.value) for e in at.exception]


def test_points_de_vente_filtres(at):
    goto(at, "views/carte_interactive.py", "points-de-vente")
    at.selectbox(key="ci_region").set_value("Casablanca-Settat").run()
    assert not at.exception, [str(e.value) for e in at.exception]
    at.selectbox(key="ci_region").set_value("Toutes").run()
    at.radio(key="ci_metrique").set_value("Nombre d'annonces").run()
    assert not at.exception, [str(e.value) for e in at.exception]


def test_modele_segments(at):
    goto(at, "views/modele.py", "modele")
    for seg in ["region", "tranche_prix", "energie", "boite", "marque"]:
        at.selectbox(key="seg_type").set_value(seg).run()
        assert not at.exception, (seg, [str(e.value) for e in at.exception])


def test_donnees_selecteurs(at):
    goto(at, "views/donnees.py", "donnees")
    at.selectbox(key="don_num").set_value("annee").run()
    at.selectbox(key="don_cat").set_value("boite_vitesses").run()
    assert not at.exception, [str(e.value) for e in at.exception]
