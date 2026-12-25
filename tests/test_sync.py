"""Cohérence des copies app/ et des artefacts dérivés (audit F2/J1).

Le projet duplique volontairement certains fichiers dans app/ (application autonome).
Ces tests échouent dès qu'une copie diverge de sa source (propagation oubliée).
"""

import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from common import load_config  # noqa: E402

CFG = load_config(ROOT / "config.yaml")


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def test_csv_app_synchronise():
    src = ROOT / CFG["data"]["processed_file"]
    copie = ROOT / "app" / "data" / "voitures_propres.csv"
    assert src.exists() and copie.exists()
    assert _sha(src) == _sha(copie), "app/data/voitures_propres.csv diverge de data/processed (relancer la synchro)"


def test_modele_app_synchronise():
    assert _sha(ROOT / "models" / "best_model.joblib") == _sha(ROOT / "app" / "models" / "best_model.joblib")


def test_metadata_app_synchronisee():
    a = json.loads((ROOT / "models" / "model_metadata.json").read_text(encoding="utf-8"))
    b = json.loads((ROOT / "app" / "models" / "model_metadata.json").read_text(encoding="utf-8"))
    assert a == b, "app/models/model_metadata.json diverge de models/model_metadata.json"


def test_villes_reference_synchronisee():
    src = ROOT / "data" / "reference" / "villes_maroc.csv"
    copie = ROOT / "app" / "data" / "villes_maroc.csv"
    assert src.exists() and copie.exists()
    assert _sha(src) == _sha(copie), "app/data/villes_maroc.csv diverge de data/reference (relancer build_city_reference.py)"


def test_toutes_les_copies_app_synchronisees():
    """Chaque artefact dupliqué dans app/ est identique octet pour octet à sa source."""
    from sync_app_copies import COPIES
    divergents = []
    for src_rel, dst_rel in COPIES:
        src, dst = ROOT / src_rel, ROOT / dst_rel
        assert src.exists(), f"source absente : {src_rel}"
        assert dst.exists(), f"copie absente : {dst_rel} (lancer scripts/sync_app_copies.py)"
        if _sha(src) != _sha(dst):
            divergents.append(dst_rel)
    assert not divergents, f"copies app/ désynchronisées : {divergents}"


def test_agregats_api_a_jour():
    """Les agrégats précalculés de l'API correspondent au jeu courant (nb de lignes)."""
    agg = json.loads((ROOT / "models" / "api_regions_stats.json").read_text(encoding="utf-8"))
    df = pd.read_csv(ROOT / CFG["data"]["processed_file"])
    assert agg["nb_lignes"] == len(df)
    assert agg["filtres"]["all"]["nb_annonces"] == int(df.dropna(subset=["region", "prix_mad"]).shape[0])
