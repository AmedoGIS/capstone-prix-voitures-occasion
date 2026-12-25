"""Agrégats régionaux précalculés pour l'API (audit H2).

L'API /regions ne doit pas dépendre de la présence du CSV brut de modélisation
(absent des images de déploiement) : ce script calcule, à partir du jeu structuré
(data/processed/voitures_propres.csv, lecture seule), les statistiques par région
pour l'ensemble du jeu et pour chaque filtre marque / énergie / marque+énergie,
puis les écrit dans models/api_regions_stats.json (mêmes calculs que la carte de
l'application : core.geo.region_stats).

Lancement depuis la racine : python scripts/preprocessing/build_api_aggregates.py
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
from core.geo import region_stats  # noqa: E402

OUT = ROOT / "models" / "api_regions_stats.json"


def _bloc(df: pd.DataFrame) -> dict:
    res = region_stats(df)
    stats = res["stats"]
    return {
        "prix_median_national": None if pd.isna(res["national_median"]) else round(float(res["national_median"]), 2),
        "nb_annonces": int(res["national_count"]),
        "regions": [
            {
                "region": r["region_geo"],
                "prix_median_mad": None if pd.isna(r["prix_median"]) else round(float(r["prix_median"]), 2),
                "prix_moyen_mad": None if pd.isna(r["prix_moyen"]) else round(float(r["prix_moyen"]), 2),
                "nb_annonces": int(r["nb_annonces"]),
                "ecart_national_pct": None if pd.isna(r["ecart_national_pct"]) else round(float(r["ecart_national_pct"]), 2),
            }
            for r in stats.to_dict("records")
        ],
    }


def main():
    cfg = load_config()
    df = pd.read_csv(ROOT / cfg["data"]["processed_file"])
    filtres = {"all": _bloc(df)}
    for m in sorted(df["marque"].dropna().unique()):
        filtres[f"marque:{m}"] = _bloc(df[df["marque"] == m])
    for e in sorted(df["energie"].dropna().unique()):
        filtres[f"energie:{e}"] = _bloc(df[df["energie"] == e])
    for (m, e), g in df.dropna(subset=["marque", "energie"]).groupby(["marque", "energie"]):
        filtres[f"marque:{m}|energie:{e}"] = _bloc(g)
    out = {
        "genere_par": "scripts/preprocessing/build_api_aggregates.py",
        "source": cfg["data"]["processed_file"],
        "nb_lignes": int(len(df)),
        "filtres": filtres,
    }
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    print(f"Écrit : {OUT.relative_to(ROOT)} ({len(filtres)} blocs de filtres, {OUT.stat().st_size / 1024:.0f} Ko)")


if __name__ == "__main__":
    main()
