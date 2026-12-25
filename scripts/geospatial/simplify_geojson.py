"""Allège app/maroc_regions.geojson (audit E4).

Simplifie chaque polygone régional (tolerance ~500 m, topologie préservée) et arrondit
les coordonnées à 4 décimales (~11 m). L'original complet est déplacé dans _a_supprimer/.

Lancement depuis la racine : python scripts/geospatial/simplify_geojson.py
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from shapely.geometry import mapping, shape

ROOT = Path(__file__).resolve().parents[2]
GEO = ROOT / "app" / "maroc_regions.geojson"
BACKUP = ROOT / "_a_supprimer" / "maroc_regions_full.geojson"
TOLERANCE = 0.005  # degrés (~500 m)


def _round_coords(obj):
    if isinstance(obj, (list, tuple)):
        if obj and isinstance(obj[0], (int, float)):
            return [round(float(x), 4) for x in obj]
        return [_round_coords(x) for x in obj]
    return obj


def main() -> None:
    avant = GEO.stat().st_size
    g = json.loads(GEO.read_text(encoding="utf-8"))
    out_features = []
    pts_avant = pts_apres = 0
    for f in g["features"]:
        geom = shape(f["geometry"])
        if geom.geom_type == "Polygon":
            pts_avant += len(geom.exterior.coords)
        simp = geom.simplify(TOLERANCE, preserve_topology=True)
        # arrondi des coordonnées et nettoyage des doublons consécutifs après arrondi
        geo = _round_coords(mapping(simp))
        coords = geo["coordinates"]
        propre = []
        for ring in coords:
            r = [pt for i, pt in enumerate(ring) if i == 0 or pt != ring[i - 1]]
            if len(r) < 4:
                r = ring
            propre.append(r)
        geo["coordinates"] = propre
        pts_apres += len(propre[0])
        out_features.append({
            "type": "Feature",
            "properties": {"nom_region": f["properties"]["nom_region"]},
            "geometry": geo,
        })
    g["features"] = out_features
    g.pop("crs", None)  # WGS84 implicite en GeoJSON (RFC 7946)
    if not BACKUP.exists():
        BACKUP.parent.mkdir(exist_ok=True)
        shutil.copy2(GEO, BACKUP)
    GEO.write_text(json.dumps(g, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    apres = GEO.stat().st_size
    print(f"{len(out_features)} régions ; points {pts_avant} -> {pts_apres} ; "
          f"taille {avant / 1e6:.2f} Mo -> {apres / 1e6:.2f} Mo")


if __name__ == "__main__":
    main()
