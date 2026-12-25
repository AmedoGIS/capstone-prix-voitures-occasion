"""Logique d'estimation V4 : prédiction (locale ou API), comparables, presets.

Les règles d'inférence (features dérivées, intervalle 80 %) vivent dans
`core.domain`, partagé avec l'API FastAPI : aucune copie divergente.
"""

from __future__ import annotations

import pandas as pd

from .data import app_cfg
from .domain import KM_PAR_AN_MAX_DEFAULT, REFERENCE_YEAR_DEFAULT, build_feature_frame
from .geo import normalize_city, REGION_CENTROIDS


def estimate_price(*, model, meta: dict, annee: int, kilometrage: float, marque: str,
                   modele_norm: str, energie: str, boite_vitesses: str, region: str,
                   api_url: str = "") -> tuple[float, bool]:
    """Retourne (prix_mad, via_api). Lève ValueError si aucun modèle ni API."""
    ref_year = int(meta.get("reference_year", REFERENCE_YEAR_DEFAULT))
    km_max = float(meta.get("km_par_an_max", KM_PAR_AN_MAX_DEFAULT))
    ligne = build_feature_frame(
        annee=annee, kilometrage=kilometrage, marque=marque, modele_norm=modele_norm,
        energie=energie, boite_vitesses=boite_vitesses, region=region,
        reference_year=ref_year, km_par_an_max=km_max)
    if api_url:
        import requests
        # Contrat API explicite (audit F3/H1) : champs bruts uniquement,
        # age_vehicule et km_par_an sont recalculés côté serveur.
        payload = {
            "annee": int(annee),
            "kilometrage": float(kilometrage),
            "marque": marque,
            "modele_norm": modele_norm,
            "energie": energie,
            "boite_vitesses": boite_vitesses,
            "region": region,
        }
        resp = requests.post(f"{api_url.rstrip('/')}/predict", json=payload, timeout=10)
        resp.raise_for_status()
        return float(resp.json()["prix_mad_estime"]), True
    if model is None:
        raise ValueError("Modèle non disponible (models/best_model.joblib absent).")
    return float(model.predict(ligne)[0]), False


def region_for_city(df: pd.DataFrame, ville: str, cities: pd.DataFrame) -> str:
    if ville and "ville" in df and "region" in df:
        sub = df.loc[df["ville"] == ville, "region"].dropna()
        if len(sub):
            return str(sub.mode().iloc[0])
    if not cities.empty:
        cle = normalize_city(ville)
        hit = cities.loc[cities["ville_norm"] == cle, "region"]
        if len(hit):
            return str(hit.iloc[0])
    return "Inconnu"


def find_comparables(df: pd.DataFrame, *, marque: str | None, modele_norm: str | None,
                     annee: int, kilometrage: float, energie: str | None = None,
                     boite_vitesses: str | None = None, n: int = 6) -> pd.DataFrame:
    """Annonces réelles les plus proches, avec élargissement graduel et tracé (audit O2).

    Ordre : marque + modèle → marque seule → énergie + boîte → toutes les annonces
    du millésime (±3 ans). La colonne `_criteres` indique le niveau retenu.
    """
    d = df.dropna(subset=["prix_mad"]).copy()
    if "annee" in d:
        d["annee"] = pd.to_numeric(d["annee"], errors="coerce")
        d = d[d["annee"].notna()]
        d = d[d["annee"].between(annee - 3, annee + 3)]
    if d.empty:
        return d
    d["_d_annee"] = (d["annee"] - annee).abs()
    d["_d_km"] = (pd.to_numeric(d["kilometrage"], errors="coerce").fillna(kilometrage) - kilometrage).abs()

    actif = lambda v: bool(v) and v not in ("Inconnu", "Toutes", "Tous", "Tous les modèles")
    etapes = []
    if actif(marque) and actif(modele_norm):
        etapes.append(("marque + modèle", (d["marque"] == marque) & (d["modele_norm"] == modele_norm)))
    if actif(marque):
        etapes.append(("marque", d["marque"] == marque))
    if actif(energie) and actif(boite_vitesses):
        etapes.append(("énergie + boîte", (d["energie"] == energie) & (d["boite_vitesses"] == boite_vitesses)))
    etapes.append(("tous les véhicules du millésime", pd.Series(True, index=d.index)))

    niveau, selection = etapes[-1]
    for lib, mask in etapes:
        if mask.any():
            niveau, selection = lib, mask
            break
    d = d[selection]
    d["_criteres"] = niveau
    d = d.sort_values(["_d_annee", "_d_km", "prix_mad"])
    cols = [c for c in ["marque", "modele_norm", "annee", "kilometrage", "energie",
                        "boite_vitesses", "region", "prix_mad", "lien", "_criteres"] if c in d.columns]
    return d[cols].head(n)


def price_history_df(df: pd.DataFrame, marque: str | None = None, modele: str | None = None,
                     reference_year: int = 2026) -> pd.DataFrame:
    """Série réelle : médiane par millésime pour la sélection (pour tests et tableaux)."""
    d = df.dropna(subset=["annee", "prix_mad"]).copy()
    d["annee"] = d["annee"].astype(int)
    d = d[(d["annee"] >= 2000) & (d["annee"] <= reference_year)]
    if marque and marque not in ("Toutes", ""):
        d = d[d["marque"] == marque]
    if modele and modele not in ("Tous", "Tous les modèles", "Inconnu", ""):
        d = d[d["modele_norm"] == modele]
    if d.empty:
        return pd.DataFrame(columns=["annee", "prix_median", "nb_annonces"])
    g = d.groupby("annee")["prix_mad"].agg(prix_median="median", nb_annonces="count").reset_index()
    return g.sort_values("annee")


def default_presets(df: pd.DataFrame, cfg: dict | None = None) -> list[dict]:
    """Exemples de véhicules réels (valeurs courantes du jeu, non inventées)."""
    cfg = cfg or app_cfg()
    return [
        {"label": "Dacia Sandero 2020 · Diesel · Manuelle · Casablanca",
         "marque": "Dacia", "modele_norm": "Sandero", "annee": 2020, "kilometrage": 60000,
         "energie": "Diesel", "boite_vitesses": "Manuelle", "ville": "Casablanca"},
        {"label": "Peugeot 208 2021 · Essence · Manuelle · Rabat",
         "marque": "Peugeot", "modele_norm": "208", "annee": 2021, "kilometrage": 45000,
         "energie": "Essence", "boite_vitesses": "Manuelle", "ville": "Rabat"},
        {"label": "Mercedes-Benz C220D 2022 · Diesel · Automatique · Casablanca",
         "marque": "Mercedes-Benz", "modele_norm": "C220D", "annee": 2022, "kilometrage": 61400,
         "energie": "Diesel", "boite_vitesses": "Automatique", "ville": "Casablanca"},
        {"label": "Renault Clio 2018 · Diesel · Manuelle · Marrakech",
         "marque": "Renault", "modele_norm": "Clio", "annee": 2018, "kilometrage": 92000,
         "energie": "Diesel", "boite_vitesses": "Manuelle", "ville": "Marrakech"},
    ]
