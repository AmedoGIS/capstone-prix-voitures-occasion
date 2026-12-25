"""Résumé chiffré du jeu de données pour l'application V3 (app/data/dataset_summary.json).

Compte réellement (pas de valeurs déclarées) : lignes des lots bruts, annonces
uniques, nombre de lots, lignes structurées, colonnes, régions, dernière page du
checkpoint. Lu par `app/core/data.py:load_summary()` (pages Accueil et Données).

Lancement depuis la racine : python scripts/preprocessing/build_dataset_summary.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "app"))
from common import load_config  # noqa: E402
from core.geo import normalize_city  # noqa: E402

CFG = load_config()
RAW_DIR = ROOT / CFG["data"]["raw_dir"]
PROCESSED = ROOT / CFG["data"]["processed_file"]
CHECKPOINT = ROOT / CFG["data"]["checkpoint_file"]
CITIES = ROOT / "app" / "data" / "villes_maroc.csv"
OUT = ROOT / "app" / "data" / "dataset_summary.json"


def main() -> None:
    lots = sorted(RAW_DIR.glob("lot_*.csv"))
    frames = [pd.read_csv(f, usecols=["id_annonce"]) for f in lots]
    brut = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=["id_annonce"])
    df = pd.read_csv(PROCESSED, usecols=["id_annonce", "region", "marque", "prix_mad", "ville", "date_collecte"])
    checkpoint = json.loads(CHECKPOINT.read_text(encoding="utf-8")) if CHECKPOINT.exists() else {}
    cities = pd.read_csv(CITIES)
    geocodees = int(df["ville"].map(normalize_city).isin(set(cities["ville_norm"])).sum())
    date_max = pd.to_datetime(df["date_collecte"], errors="coerce", utc=True).max()
    resume = {
        "lignes_brutes_lots": int(len(brut)),
        "lots_scrapes": int(len(lots)),
        "annonces_uniques": int(brut["id_annonce"].nunique()),
        "lignes_structurees": int(len(df)),
        "colonnes_structurees": int(len(pd.read_csv(PROCESSED, nrows=1).columns)),
        "regions_couvertes": int(df["region"].nunique()),
        "marques_validees": int(df["marque"].nunique()),
        "prix_median_mad": float(df["prix_mad"].median()),
        "derniere_page_collectee": int(checkpoint.get("last_page", 0)),
        "villes_reference": int(len(cities)),
        "villes_geocodees": int(len(cities)),
        "lignes_geocodees": geocodees,
        "couverture_geocodage_pct": round(geocodees / len(df) * 100, 2) if len(df) else 0.0,
        "lignes_region_manquante": int(df["region"].isna().sum()),
        "part_casablanca_pct": round(float((df["region"] == "Casablanca-Settat").mean() * 100), 1),
        "date_collecte_max": (date_max.strftime("%d/%m/%Y") if pd.notna(date_max) else ""),
        "source": "data/raw/lot_*.csv + data/processed/voitures_propres.csv (compté par build_dataset_summary.py)",
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(resume, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(resume, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
