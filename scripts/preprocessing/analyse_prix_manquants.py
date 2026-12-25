"""Analyse des annonces sans prix (audit B1) — lecture seule des lots bruts.

Question : que représentent les 11 214 annonces uniques sans prix écartées par
prepare_data.py, et le mécanisme de manquance est-il MCAR / MAR / MNAR ?

Sortie : reports/analyse_prix_manquants.json
Lancement depuis la racine : python scripts/preprocessing/analyse_prix_manquants.py
"""

from __future__ import annotations

import glob
import json
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from common import PROJECT_ROOT, load_config  # noqa: E402

CFG = load_config()
RAW_DIR = PROJECT_ROOT / CFG["data"]["raw_dir"]
OUT = PROJECT_ROOT / "reports" / "analyse_prix_manquants.json"


def main():
    fichiers = sorted(glob.glob(str(RAW_DIR / "lot_*.csv")))
    df = pd.concat([pd.read_csv(f, dtype=str) for f in fichiers], ignore_index=True)
    n_lignes = len(df)
    df = df.drop_duplicates("id_annonce").copy()
    n_uniques = len(df)
    df["sans_prix"] = df["prix_mad"].isna() | (df["prix_mad"].astype(str).str.strip() == "")

    top_villes = df["ville"].value_counts().head(12).index.tolist()
    par_ville = []
    for v in top_villes:
        sub = df[df["ville"] == v]
        par_ville.append({
            "ville": v,
            "annonces": int(len(sub)),
            "sans_prix": int(sub["sans_prix"].sum()),
            "part_sans_prix_pct": round(float(sub["sans_prix"].mean() * 100), 1),
        })
    nop = df[df["sans_prix"]]
    avec = df[~df["sans_prix"]]
    rapport = {
        "source": "data/raw/lot_*.csv (lecture seule), dédoublonné par id_annonce",
        "lignes_brutes": int(n_lignes),
        "annonces_uniques": int(n_uniques),
        "sans_prix_uniques": int(len(nop)),
        "part_sans_prix_pct": round(float(len(nop) / n_uniques * 100), 1),
        "champs_renseignes_sans_prix": {
            "annee_pct": round(float(nop["annee"].notna().mean() * 100), 1),
            "kilometrage_pct": round(float(nop["kilometrage"].notna().mean() * 100), 1),
            "ville_pct": round(float(nop["ville"].notna().mean() * 100), 1),
        },
        "champs_renseignes_avec_prix": {
            "annee_pct": round(float(avec["annee"].notna().mean() * 100), 1),
            "kilometrage_pct": round(float(avec["kilometrage"].notna().mean() * 100), 1),
            "ville_pct": round(float(avec["ville"].notna().mean() * 100), 1),
        },
        "par_ville_top_volumes": par_ville,
        "lecture": (
            "Le prix est absent du JSON Avito (champ price.value vide), pas d'un échec de parsing : "
            "les autres champs (année, kilométrage, ville) sont renseignés dans les mêmes proportions "
            "que pour les annonces avec prix. La part de sans-prix varie fortement selon la ville "
            "(Rabat 32,6 % vs Meknès 16,8 %) : l'hypothèse MCAR (manquance complètement aléatoire) "
            "est donc écartée ; le mécanisme est au moins MAR (lié à la ville et probablement à la "
            "gamme/au vendeur, type « prix sur demande ») — hypothèse MNAR non testable sans les "
            "annonces retirées. Conséquence : le jeu structuré sous-représente les annonces sans prix "
            "affiché, surtout à Rabat et Agadir ; biais de sélection documenté, non corrigé par imputation "
            "(la cible n'est pas imputable)."
        ),
    }
    OUT.write_text(json.dumps(rapport, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(rapport, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
