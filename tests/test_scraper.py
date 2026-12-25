"""Tests unitaires du collecteur (scripts/scraping/scrape_avito.py) — audit B3/J1.

Aucun accès réseau : le HTML et la session HTTP sont simulés.
"""

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "scrape_avito", ROOT / "scripts" / "scraping" / "scrape_avito.py")
sc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sc)


def _html(ads):
    data = {"props": {"pageProps": {"componentProps": {"ads": {"ads": ads}}}}}
    return f'<html><script id="__NEXT_DATA__" type="application/json">{json.dumps(data)}</script></html>'


def _annonce(aid, sujet="Dacia Sandero 2020", prix=120000):
    return {
        "listId": aid, "subject": sujet, "price": {"value": prix},
        "params": {"secondary": [
            {"key": "regdate", "value": 2020}, {"key": "mileage_exact", "value": 60000},
            {"key": "bv", "value": "Manuelle"}, {"key": "fuel", "value": "Diesel"},
        ]},
        "location": "Casablanca", "cityId": "1", "areaId": "2",
        "date": "2026-12-01T10:00:00Z", "href": "/fr/annonce/1",
    }


def test_parse_subject():
    assert sc.parse_subject("BMW X3 Pack M") == ("BMW", "X3 Pack M")
    assert sc.parse_subject("Clio") == ("Clio", None)
    assert sc.parse_subject(None) == (None, None)
    assert sc.parse_subject("  ") == ("", None)


def test_extract_annonce():
    a = sc.extract_annonce(_annonce(123, "Peugeot 208 essence", 145000))
    assert a["id_annonce"] == 123
    assert a["marque"] == "Peugeot" and a["modele"] == "208 essence"
    assert a["prix_mad"] == 145000
    assert a["annee"] == 2020 and a["kilometrage"] == 60000
    assert a["boite_vitesses"] == "Manuelle" and a["energie"] == "Diesel"
    assert a["ville"] == "Casablanca" and a["lien"] == "/fr/annonce/1"
    # horodatage UTC explicite (suffixe +00:00)
    assert a["date_collecte"].endswith("+00:00")


def test_parse_next_data_ok():
    annonces, has_next = sc.parse_next_data(_html([_annonce(1), _annonce(2)]), page=1)
    assert [a["id_annonce"] for a in annonces] == [1, 2]
    assert has_next is True


def test_parse_next_data_sans_script():
    annonces, has_next = sc.parse_next_data("<html><body>rien</body></html>", page=3)
    assert annonces == [] and has_next is False


def test_parse_next_data_structure_inconnue():
    html = '<script id="__NEXT_DATA__" type="application/json">{"props": {}}</script>'
    annonces, has_next = sc.parse_next_data(html, page=4)
    assert annonces == [] and has_next is False


def test_parse_next_data_ignore_sans_id():
    annonces, _ = sc.parse_next_data(_html([_annonce(None), _annonce(5)]), page=1)
    assert [a["id_annonce"] for a in annonces] == [5]


def test_dedup_annonces():
    a, b, c = (sc.extract_annonce(_annonce(1)), sc.extract_annonce(_annonce(1)),
               sc.extract_annonce(_annonce(2)))
    out = sc.dedup_annonces([a, b, c])
    assert [x["id_annonce"] for x in out] == [1, 2]


class _Resp:
    def __init__(self, text, code=200):
        self.text, self.status_code = text, code

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")


class _Session:
    """Session simulée : échoue `echecs` fois puis renvoie le HTML."""

    def __init__(self, echecs, html):
        self.echecs, self.html, self.appels = echecs, html, 0

    def get(self, url, **kwargs):
        self.appels += 1
        assert "User-Agent" in kwargs.get("headers", {})
        if self.appels <= self.echecs:
            raise ConnectionError("panne réseau simulée")
        return _Resp(self.html)


def test_fetch_page_reessaye_puis_reussit(monkeypatch):
    monkeypatch.setattr(sc, "BACKOFF_BASE", 0.0)
    monkeypatch.setattr(sc.time, "sleep", lambda *_: None)
    sess = _Session(echecs=2, html=_html([_annonce(7)]))
    annonces, has_next = sc.fetch_page(2, session=sess)
    assert sess.appels == 3 and has_next and annonces[0]["id_annonce"] == 7


def test_fetch_page_echec_trace(monkeypatch):
    monkeypatch.setattr(sc, "BACKOFF_BASE", 0.0)
    monkeypatch.setattr(sc.time, "sleep", lambda *_: None)
    sess = _Session(echecs=99, html="")
    with pytest.raises(RuntimeError):
        sc.fetch_page(1, session=sess)
    assert sess.appels == sc.MAX_RETRIES


def test_configuration_honnete():
    assert sc.MAX_RETRIES >= 3
    assert "Chrome" not in sc.USER_AGENT and "Mozilla" not in sc.USER_AGENT
    assert sc.LOT_SIZE > 0 and sc.REQUEST_TIMEOUT > 0
