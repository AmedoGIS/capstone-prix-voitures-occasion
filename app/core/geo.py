"""Géographie V3 : alias des régions, centroïdes, agrégats régionaux et points de vente."""

from __future__ import annotations

import re
import unicodedata

import pandas as pd

# Le GeoJSON utilise des noms légèrement différents du jeu de données (V2 corrigé).
REGION_ALIAS = {
    "Casablanca-Settat": "Grand Casablanca-Settat",
    "Rabat-Salé-Kénitra": "Rabat-Salé-Kénitra",
    "Tanger-Tétouan-Al Hoceïma": "Tanger-Tétouan-Al Hoceima",
    "Marrakech-Safi": "Marrakech-Safi",
    "Fès-Meknès": "Fés-Meknés",
    "Souss-Massa": "Souss-Massa",
    "Oriental": "Oriental",
    "Drâa-Tafilalet": "Drâa-Tafilalet",
    "Guelmim-Oued Noun": "Guelmim-Oued Noun",
    "Laâyoune-Sakia El Hamra": "Laayoune-Sakia El Hamra",
    "Dakhla-Oued Ed-Dahab": "Eddakhla-Oued Eddahab",
    "Béni Mellal-Khénifra": "Béni Mellal-Khénifra",
}

# Centroïdes approximatifs des 12 régions (repli pour les villes non géocodées).
REGION_CENTROIDS = {
    "Casablanca-Settat": (33.15, -7.35),
    "Rabat-Salé-Kénitra": (34.10, -6.45),
    "Tanger-Tétouan-Al Hoceïma": (35.25, -5.45),
    "Fès-Meknès": (33.90, -4.90),
    "Marrakech-Safi": (31.65, -8.55),
    "Souss-Massa": (30.15, -9.25),
    "Oriental": (34.35, -2.55),
    "Béni Mellal-Khénifra": (32.45, -6.50),
    "Drâa-Tafilalet": (31.20, -5.20),
    "Guelmim-Oued Noun": (28.90, -10.00),
    "Laâyoune-Sakia El Hamra": (26.85, -13.00),
    "Dakhla-Oued Ed-Dahab": (23.70, -15.90),
}


def region_geojson(region):
    return REGION_ALIAS.get(region, region)


def normalize_city(v) -> str | None:
    """Clé de jointure normalisée (identique au référentiel villes_maroc.csv)."""
    if pd.isna(v):
        return None
    v = str(v).strip().lower()
    v = unicodedata.normalize("NFKD", v)
    v = "".join(c for c in v if not unicodedata.combining(c))
    v = re.sub(r"[’'\"]", "'", v)
    v = re.sub(r"[\s\-]+", "_", v)
    v = re.sub(r"_+", "_", v).strip("_")
    return v


def appliquer_filtres(df: pd.DataFrame, *, marque=None, modele=None, energie=None,
                      boite=None, region=None, annee_min=None, annee_max=None) -> pd.DataFrame:
    """Filtre les annonces selon les critères choisis (None / « Toutes » = pas de filtre)."""
    out = df
    def _actif(v):
        return v is not None and v not in ("Toutes", "Tous", "Tous les modèles", "Toutes les énergies", "")
    if _actif(marque):
        out = out[out["marque"] == marque]
    if _actif(modele):
        out = out[out["modele_norm"] == modele]
    if _actif(energie):
        out = out[out["energie"] == energie]
    if _actif(boite):
        out = out[out["boite_vitesses"] == boite]
    if _actif(region):
        out = out[out["region"] == region]
    if annee_min is not None:
        out = out[out["annee"].isna() | (out["annee"] >= annee_min)]
    if annee_max is not None:
        out = out[out["annee"].isna() | (out["annee"] <= annee_max)]
    return out


def region_stats(df_filtre: pd.DataFrame) -> dict:
    """Statistiques par région (12 régions du GeoJSON, même sans annonce) + national."""
    geo_names = [region_geojson(r) for r in REGION_CENTROIDS]
    d = df_filtre.dropna(subset=["region", "prix_mad"]).copy()
    d["region_geo"] = d["region"].map(region_geojson)
    national_median = float(d["prix_mad"].median()) if len(d) else float("nan")
    national_count = int(len(d))
    grp = d.groupby("region_geo")["prix_mad"].agg(["median", "mean", "count"])
    rows = []
    for geo_name in geo_names:
        if geo_name in grp.index:
            med = float(grp.loc[geo_name, "median"])
            mean = float(grp.loc[geo_name, "mean"])
            count = int(grp.loc[geo_name, "count"])
        else:
            med, mean, count = float("nan"), float("nan"), 0
        gap = ((med - national_median) / national_median * 100.0) if count and national_median else float("nan")
        rows.append({
            "region_geo": geo_name,
            "prix_median": med,
            "prix_moyen": mean,
            "nb_annonces": count,
            "ecart_national_pct": gap,
        })
    stats = pd.DataFrame(rows)
    return {
        "stats": stats,
        "national_median": national_median,
        "national_count": national_count,
        "n_filtre": int(len(df_filtre)),
    }


def city_points(df_filtre: pd.DataFrame, cities: pd.DataFrame) -> pd.DataFrame:
    """Agrège les annonces par ville géocodée (+ repli centroïde régional)."""
    d = df_filtre.dropna(subset=["region", "prix_mad"]).copy()
    if d.empty:
        return pd.DataFrame(columns=["ville", "region", "latitude", "longitude", "nb_annonces",
                                     "prix_median", "prix_moyen", "ecart_national_pct", "est_agregat"])
    d["ville_norm"] = d["ville"].map(normalize_city)
    ref = cities.drop_duplicates("ville_norm").set_index("ville_norm")
    d = d.join(ref[["latitude", "longitude"]], on="ville_norm")
    national_median = float(d["prix_mad"].median())

    matched = d.dropna(subset=["latitude", "longitude"]).copy()
    unmatched = d[d["latitude"].isna() | d["longitude"].isna()].copy()

    parts = []
    if len(matched):
        g = matched.groupby(["ville", "region"], as_index=False).agg(
            latitude=("latitude", "first"), longitude=("longitude", "first"),
            nb_annonces=("prix_mad", "count"), prix_median=("prix_mad", "median"),
            prix_moyen=("prix_mad", "mean"))
        g["est_agregat"] = False
        parts.append(g)
    if len(unmatched):
        u = unmatched.copy()
        # V3 (audit E5) : léger décalage déterministe pour ne pas superposer l'agrégat
        # sur le marqueur de la capitale régionale (même centroïde sinon).
        u["latitude"] = u["region"].map(lambda r: REGION_CENTROIDS.get(r, (31.5, -7.5))[0] - 0.22)
        u["longitude"] = u["region"].map(lambda r: REGION_CENTROIDS.get(r, (31.5, -7.5))[1] + 0.22)
        u["ville"] = "Autres localités (" + u["region"].fillna("Inconnu") + ")"
        g = u.groupby(["ville", "region"], as_index=False).agg(
            latitude=("latitude", "first"), longitude=("longitude", "first"),
            nb_annonces=("prix_mad", "count"), prix_median=("prix_mad", "median"),
            prix_moyen=("prix_mad", "mean"))
        g["est_agregat"] = True
        parts.append(g)

    pts = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()
    if pts.empty:
        return pts
    pts["ecart_national_pct"] = (pts["prix_median"] - national_median) / national_median * 100.0
    pts = pts.sort_values("nb_annonces", ascending=False).reset_index(drop=True)
    return pts


def geo_coverage(cities: pd.DataFrame) -> dict:
    return {"villes_reference": int(len(cities))}
