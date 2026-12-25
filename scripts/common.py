"""Loader de configuration partagé (chapitre 6 du cours : config, pas de constantes en dur)."""

from pathlib import Path

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = PROJECT_ROOT / "config.yaml"


def load_config(path=None) -> dict:
    """Charge config.yaml (defaut : racine du projet). Retourne un dict."""
    cfg_path = Path(path) if path else CONFIG_PATH
    with open(cfg_path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def groupe_key(df, cfg) -> "pd.Series":
    """Clé de groupe anti-fuite (audit C3) : une annonce et ses quasi-doublons
    (mêmes valeurs des colonnes configurées) doivent rester dans le même pli."""
    cols = cfg["evaluation"].get("group_columns", ["sujet", "prix_mad", "annee", "kilometrage", "ville"])
    return df[cols].fillna("NA").astype(str).agg("|".join, axis=1)


def split_groupes(df, cfg):
    """Indices (train, test) du split groupé déterministe (même graine que config).

    Retourne (idx_train, idx_test, groups) où groups est le vecteur d'identifiants
    de groupe aligné sur les lignes de df.
    """
    import numpy as np
    import pandas as pd
    from sklearn.model_selection import GroupShuffleSplit

    ev = cfg["evaluation"]
    groups = pd.factorize(groupe_key(df, cfg))[0]
    if ev.get("group_split_strategy", "group") == "group":
        gss = GroupShuffleSplit(n_splits=1, test_size=ev["test_size"], random_state=ev["random_state"])
        idx_train, idx_test = next(gss.split(np.arange(len(df)), groups=groups))
    else:  # repli historique (split aléatoire simple) — non utilisé par défaut
        from sklearn.model_selection import train_test_split
        idx_train, idx_test = train_test_split(
            np.arange(len(df)), test_size=ev["test_size"],
            random_state=ev["random_state"], shuffle=ev["shuffle"])
    return idx_train, idx_test, groups
