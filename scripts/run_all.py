"""Pipeline complet du projet V4, dans l'ordre (remplace les commandes manuelles).

Étapes (par défaut, sans scraping réseau) :
  1. scripts/preprocessing/prepare_data.py          (lots bruts -> data/processed + rapport)
  2. scripts/geospatial/build_city_reference.py     (villes -> data/reference + app/data)
  3. scripts/geospatial/simplify_geojson.py         (GeoJSON allégé, idempotent)
  4. scripts/preprocessing/analyse_prix_manquants.py (rapport B1)
  5. scripts/preprocessing/build_dataset_summary.py (app/data/dataset_summary.json)
  6. scripts/preprocessing/build_api_aggregates.py  (models/api_regions_stats.json)
  7. scripts/modeling/train_models.py               (entraînement + comparaison + gate)
  8. scripts/modeling/evaluate_v3.py                (calibration, segments, prédictions)
  9. scripts/sync_app_copies.py                     (copies app/)
 10. pytest                                         (suite complète)

Options :
  --skip-train     ne relance pas l'entraînement (étapes 7)
  --with-scrape    lance d'abord le scraping Avito (réseau ; désactivé par défaut)
  --no-tests       ne lance pas pytest

Lancement depuis la racine : python scripts/run_all.py
"""

from __future__ import annotations

import argparse
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable


def run(titre: str, cmd: list[str]) -> None:
    print(f"\n=== {titre} ===")
    t0 = time.monotonic()
    r = subprocess.run(cmd, cwd=ROOT)
    if r.returncode != 0:
        raise SystemExit(f"ÉCHEC ({titre}) — code {r.returncode}")
    print(f"--- OK en {time.monotonic() - t0:.1f} s")


def main() -> None:
    ap = argparse.ArgumentParser(description="Pipeline complet Capstone V4")
    ap.add_argument("--skip-train", action="store_true")
    ap.add_argument("--with-scrape", action="store_true")
    ap.add_argument("--no-tests", action="store_true")
    args = ap.parse_args()

    etapes = []
    if args.with_scrape:
        etapes.append(("Scraping Avito", [PY, "scripts/scraping/scrape_avito.py"]))
    etapes += [
        ("Préparation des données", [PY, "scripts/preprocessing/prepare_data.py"]),
        ("Référentiel géographique", [PY, "scripts/geospatial/build_city_reference.py"]),
        ("Allègement du GeoJSON", [PY, "scripts/geospatial/simplify_geojson.py"]),
        ("Analyse des prix manquants", [PY, "scripts/preprocessing/analyse_prix_manquants.py"]),
        ("Résumé du jeu de données", [PY, "scripts/preprocessing/build_dataset_summary.py"]),
        ("Agrégats API régions", [PY, "scripts/preprocessing/build_api_aggregates.py"]),
    ]
    if not args.skip_train:
        etapes.append(("Entraînement et comparaison", [PY, "scripts/modeling/train_models.py"]))
    etapes += [
        ("Évaluation V4 (calibration, segments)", [PY, "scripts/modeling/evaluate_v3.py"]),
        ("Synchronisation des copies app/", [PY, "scripts/sync_app_copies.py"]),
    ]
    if not args.no_tests:
        etapes.append(("Tests pytest", [PY, "-m", "pytest", "-q"]))

    for titre, cmd in etapes:
        run(titre, cmd)
    print("\nPipeline terminé avec succès.")


if __name__ == "__main__":
    main()
