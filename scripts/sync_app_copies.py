"""Synchronise les artefacts racine vers app/ (application autonome — audit F2/L2).

Le projet duplique volontairement dans app/ ce dont l'application a besoin pour
tourner seule (Streamlit Cloud, image Docker). Ce script recopie les fichiers
sources vers leurs copies app/ ; `tests/test_sync.py` échoue si une copie diverge.

Lancement depuis la racine : python scripts/sync_app_copies.py
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "app"

# (source racine, copie app/)
COPIES = [
    ("data/processed/voitures_propres.csv", "app/data/voitures_propres.csv"),
    ("data/reference/villes_maroc.csv", "app/data/villes_maroc.csv"),
    ("reports/preparation_rapport.json", "app/data/preparation_rapport.json"),
    ("models/best_model.joblib", "app/models/best_model.joblib"),
    ("models/model_metadata.json", "app/models/model_metadata.json"),
    ("models/residual_quantiles.json", "app/models/residual_quantiles.json"),
    ("models/v3_evaluation.json", "app/models/v3_evaluation.json"),
    ("models/metrics.csv", "app/models/metrics.csv"),
    ("models/holdout_metrics.csv", "app/models/holdout_metrics.csv"),
    ("models/feature_importance.csv", "app/models/feature_importance.csv"),
    ("models/segment_metrics.csv", "app/models/segment_metrics.csv"),
    ("models/holdout_predictions.csv", "app/models/holdout_predictions.csv"),
    ("models/api_regions_stats.json", "app/models/api_regions_stats.json"),
    ("reports/shap_importance.png", "app/reports/shap_importance.png"),
]


def sync() -> list[str]:
    """Copie les fichiers si nécessaire ; retourne la liste des copies mises à jour."""
    updated = []
    for src_rel, dst_rel in COPIES:
        src, dst = ROOT / src_rel, ROOT / dst_rel
        if not src.exists():
            continue
        if dst.exists() and dst.read_bytes() == src.read_bytes():
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        updated.append(dst_rel)
    return updated


if __name__ == "__main__":
    maj = sync()
    print(f"{len(maj)} fichier(s) synchronisé(s) vers app/" + (":" if maj else "."))
    for f in maj:
        print(" -", f)
    sys.exit(0)
