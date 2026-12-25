"""Référentiel géographique V3 : coordonnées (latitude, longitude) des villes marocaines.

Le jeu Avito ne fournit que `ville` (texte) et `region` (enrichie). Pour la carte
interactive des points de vente (Leaflet + markercluster), on joint chaque ville à
un point réel (centre-ville, coordonnées WGS84 approximatives) via une clé
normalisée. Les villes absentes du référentiel sont rattachées au centroïde de
leur région (aucune donnée inventée : agrégat « autres localités »).

Sorties :
  data/reference/villes_maroc.csv   (source versionnée)
  app/data/villes_maroc.csv         (copie embarquée pour l'app autonome)
  reports/geocodage_villes.json     (taux de couverture mesuré)

Lancement depuis la racine : python scripts/geospatial/build_city_reference.py
"""

from __future__ import annotations

import json
import re
import sys
import unicodedata
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from common import load_config  # noqa: E402

CFG = load_config()
OUT_REF = ROOT / "data" / "reference" / "villes_maroc.csv"
OUT_APP = ROOT / "app" / "data" / "villes_maroc.csv"
OUT_REPORT = ROOT / "reports" / "geocodage_villes.json"

# (ville, region, latitude, longitude) — centres urbains, WGS84 (arrondi ~1 km).
VILLES = [
    # Casablanca-Settat
    ("Casablanca", "Casablanca-Settat", 33.5731, -7.5898),
    ("Mohammedia", "Casablanca-Settat", 33.6861, -7.3830),
    ("Bouskoura", "Casablanca-Settat", 33.4490, -7.6486),
    ("Berrechid", "Casablanca-Settat", 33.2655, -7.5872),
    ("Settat", "Casablanca-Settat", 33.0010, -7.6166),
    ("El Jadida", "Casablanca-Settat", 33.2316, -8.5007),
    ("Dar Bouazza", "Casablanca-Settat", 33.5139, -7.8167),
    ("Had Soualem", "Casablanca-Settat", 33.4167, -7.8500),
    ("Bouznika", "Casablanca-Settat", 33.7894, -7.1597),
    ("Benslimane", "Casablanca-Settat", 33.6138, -7.1216),
    ("Sidi Bennour", "Casablanca-Settat", 32.6522, -8.4281),
    ("Nouaceur", "Casablanca-Settat", 33.3667, -7.5833),
    ("Deroua", "Casablanca-Settat", 33.4333, -7.6167),
    ("Tit Mellil", "Casablanca-Settat", 33.5583, -7.4833),
    ("Ain Harrouda", "Casablanca-Settat", 33.6372, -7.4483),
    ("Mediouna", "Casablanca-Settat", 33.4500, -7.5167),
    ("Sidi Rahal", "Casablanca-Settat", 33.4667, -7.7833),
    ("Bir Jdid", "Casablanca-Settat", 33.3667, -7.9500),
    ("Ben Ahmed", "Casablanca-Settat", 32.9667, -7.3167),
    ("Zemamra", "Casablanca-Settat", 32.6167, -8.7000),
    ("Azemmour", "Casablanca-Settat", 33.2864, -8.3422),
    ("El Gara", "Casablanca-Settat", 33.2833, -7.4667),
    ("Oualidia", "Casablanca-Settat", 32.7333, -9.0333),
    ("El Mansouria", "Casablanca-Settat", 33.7500, -7.3000),
    ("Lahraouyine", "Casablanca-Settat", 33.5333, -7.5333),
    ("Oulad Frej", "Casablanca-Settat", 32.9667, -8.2333),
    # Rabat-Salé-Kénitra
    ("Rabat", "Rabat-Salé-Kénitra", 34.0209, -6.8416),
    ("Salé", "Rabat-Salé-Kénitra", 34.0531, -6.7985),
    ("Kénitra", "Rabat-Salé-Kénitra", 34.2610, -6.5802),
    ("Temara", "Rabat-Salé-Kénitra", 33.9287, -6.9063),
    ("Skhirat", "Rabat-Salé-Kénitra", 33.8500, -7.0300),  # V3 audit E2 : orthographe du jeu de données
    ("Tifelt", "Rabat-Salé-Kénitra", 33.8944, -6.3236),
    ("Khemisset", "Rabat-Salé-Kénitra", 33.8242, -6.0656),
    ("Sidi Slimane", "Rabat-Salé-Kénitra", 34.2646, -5.9267),
    ("Souk El Arbaa", "Rabat-Salé-Kénitra", 34.6847, -5.9989),
    ("Sidi Kacem", "Rabat-Salé-Kénitra", 34.2260, -5.7069),
    ("Sidi Allal El Bahraoui", "Rabat-Salé-Kénitra", 34.0000, -6.7000),
    ("Tamesna", "Rabat-Salé-Kénitra", 33.8667, -6.8667),
    ("Ain Aouda", "Rabat-Salé-Kénitra", 33.8000, -6.7833),
    ("Sidi Yahya El Gharb", "Rabat-Salé-Kénitra", 34.3000, -5.9333),
    ("Jorf El Melha", "Rabat-Salé-Kénitra", 34.4333, -5.6333),
    ("Mechra Bel Ksiri", "Rabat-Salé-Kénitra", 34.5833, -5.9667),
    ("Rommani", "Rabat-Salé-Kénitra", 33.5333, -6.6000),
    ("Ain Attig", "Rabat-Salé-Kénitra", 33.8667, -6.9500),
    # Tanger-Tétouan-Al Hoceïma
    ("Tanger", "Tanger-Tétouan-Al Hoceïma", 35.7595, -5.8340),
    ("Tétouan", "Tanger-Tétouan-Al Hoceïma", 35.5785, -5.3684),
    ("Larache", "Tanger-Tétouan-Al Hoceïma", 35.1932, -6.1557),
    ("Al Hoceima", "Tanger-Tétouan-Al Hoceïma", 35.2517, -3.9372),
    ("Ksar el-Kebir", "Tanger-Tétouan-Al Hoceïma", 35.0011, -5.9043),
    ("Chefchaouen", "Tanger-Tétouan-Al Hoceïma", 35.1688, -5.2636),
    ("Ouazzane", "Tanger-Tétouan-Al Hoceïma", 34.7981, -5.5781),
    ("Martil", "Tanger-Tétouan-Al Hoceïma", 35.6167, -5.2739),
    ("Mdiq", "Tanger-Tétouan-Al Hoceïma", 35.6821, -5.3226),
    ("Fnideq", "Tanger-Tétouan-Al Hoceïma", 35.8478, -5.3540),
    ("Moulay Bousselham", "Tanger-Tétouan-Al Hoceïma", 34.8786, -6.2933),
    ("Asilah", "Tanger-Tétouan-Al Hoceïma", 35.4656, -6.0344),
    ("Imzouren", "Tanger-Tétouan-Al Hoceïma", 35.1500, -3.8500),
    # Fès-Meknès
    ("Fès", "Fès-Meknès", 34.0181, -5.0078),
    ("Meknès", "Fès-Meknès", 33.8935, -5.5473),
    ("Taza", "Fès-Meknès", 34.2133, -4.0103),
    ("Sefrou", "Fès-Meknès", 33.8315, -4.8281),
    ("Azrou", "Fès-Meknès", 33.4343, -5.2213),
    ("Ifrane", "Fès-Meknès", 33.5264, -5.1105),
    ("Taounate", "Fès-Meknès", 34.5364, -4.6389),
    ("El Hajeb", "Fès-Meknès", 33.6900, -5.3700),
    ("Ain Taoujdate", "Fès-Meknès", 33.9444, -5.2111),
    ("Tahla", "Fès-Meknès", 34.0500, -4.4167),
    # Marrakech-Safi
    ("Marrakech", "Marrakech-Safi", 31.6295, -7.9811),
    ("Safi", "Marrakech-Safi", 32.2994, -9.2372),
    ("Essaouira", "Marrakech-Safi", 31.5085, -9.7595),
    ("El Kelâa des Sraghna", "Marrakech-Safi", 32.0522, -7.4069),
    ("Ben Guerir", "Marrakech-Safi", 32.2381, -7.9500),
    ("Youssoufia", "Marrakech-Safi", 32.2462, -8.5294),
    ("Chichaoua", "Marrakech-Safi", 31.5456, -8.7628),
    ("Imintanoute", "Marrakech-Safi", 31.1714, -8.8472),
    ("Echemmaia", "Marrakech-Safi", 32.0667, -8.6167),
    ("Ait Ourir", "Marrakech-Safi", 31.5653, -7.6626),
    # Souss-Massa
    ("Agadir", "Souss-Massa", 30.4278, -9.5981),
    ("Inzegan", "Souss-Massa", 30.3556, -9.5390),  # V3 audit E2 : orthographe du jeu de données (Inezgane)
    ("Tiznit", "Souss-Massa", 29.6974, -9.7316),
    ("Taroudant", "Souss-Massa", 30.4703, -8.8760),
    ("Ait Melloul", "Souss-Massa", 30.3397, -9.5022),
    ("Ouled Teïma", "Souss-Massa", 30.3944, -9.2097),
    ("Biougra", "Souss-Massa", 30.2125, -9.3708),
    ("Agadir Melloul", "Souss-Massa", 30.2167, -9.5500),
    ("Tata", "Souss-Massa", 29.7441, -7.9732),
    ("Dcheira", "Souss-Massa", 30.3567, -9.5022),
    # Béni Mellal-Khénifra
    ("Béni Mellal", "Béni Mellal-Khénifra", 32.3373, -6.3498),
    ("Khouribga", "Béni Mellal-Khénifra", 32.8811, -6.9063),
    ("Khénifra", "Béni Mellal-Khénifra", 32.9340, -5.6676),
    ("Fquih Ben Saleh", "Béni Mellal-Khénifra", 32.5021, -6.6876),
    ("Oued Zem", "Béni Mellal-Khénifra", 32.8627, -6.5731),
    ("Kasba Tadla", "Béni Mellal-Khénifra", 32.5992, -6.2692),
    ("Azilal", "Béni Mellal-Khénifra", 31.9618, -6.5723),
    ("Souk Sebt Ouled Nemma", "Béni Mellal-Khénifra", 32.5167, -6.7167),
    ("Mrir't", "Béni Mellal-Khénifra", 32.4167, -6.3667),
    # Oriental
    ("Oujda", "Oriental", 34.6814, -1.9086),
    ("Nador", "Oriental", 35.1681, -2.9335),
    ("Berkane", "Oriental", 34.9200, -2.3200),
    ("Taourirt", "Oriental", 34.4073, -2.8975),
    ("Guercif", "Oriental", 34.2254, -3.3600),
    ("Driouch", "Oriental", 34.9100, -3.3800),
    ("Zaïo", "Oriental", 34.9394, -2.7331),
    ("Saidia", "Oriental", 35.0850, -2.2370),
    ("Bouarfa", "Oriental", 32.5322, -1.9627),
    ("Ahfir", "Oriental", 34.9533, -2.1000),
    ("Jrada", "Oriental", 34.3100, -2.1600),  # V3 audit E2 : orthographe du jeu de données (Jerada)
    # Drâa-Tafilalet
    ("Errachidia", "Drâa-Tafilalet", 31.9314, -4.4245),
    ("Ouarzazate", "Drâa-Tafilalet", 30.9335, -6.9370),
    ("Midelt", "Drâa-Tafilalet", 32.6852, -4.7448),
    ("Tinghir", "Drâa-Tafilalet", 31.5147, -5.5322),
    ("Zagora", "Drâa-Tafilalet", 30.3325, -5.8381),
    ("Missour", "Drâa-Tafilalet", 33.0417, -3.9972),
    ("Arfoud", "Drâa-Tafilalet", 31.4353, -4.2328),  # V3 audit E2 : orthographe du jeu de données (Erfoud)
    ("Kalaat M'Gouna", "Drâa-Tafilalet", 31.2425, -6.9836),
    ("Boumalne Dades", "Drâa-Tafilalet", 31.3736, -5.9953),
    # Guelmim-Oued Noun
    ("Guelmim", "Guelmim-Oued Noun", 28.9869, -10.0573),
    ("Tan-Tan", "Guelmim-Oued Noun", 28.4378, -11.1032),
    ("Sidi Ifni", "Guelmim-Oued Noun", 29.3797, -10.1727),
    ("Assa", "Guelmim-Oued Noun", 28.6083, -9.4286),
    ("Bouizakarne", "Guelmim-Oued Noun", 29.1833, -9.7167),
    # Laâyoune-Sakia El Hamra
    ("Laâyoune", "Laâyoune-Sakia El Hamra", 27.1536, -13.2033),
    ("Boujdour", "Laâyoune-Sakia El Hamra", 26.1265, -14.4852),
    ("Es-Semara", "Laâyoune-Sakia El Hamra", 26.7394, -11.6719),
    # Dakhla-Oued Ed-Dahab
    ("Dakhla", "Dakhla-Oued Ed-Dahab", 23.6848, -15.9580),
    # --- V3 (audit E2) : 15 villes présentes dans le jeu et déjà mappées vers une région,
    #     absentes du référentiel V2 (coordonnées de centre-ville, WGS84, ~1 km) ---
    ("Laattaouia", "Marrakech-Safi", 31.8340, -7.3190),
    ("Outat El Haj", "Fès-Meknès", 33.3480, -3.6930),
    ("Er-Rich", "Drâa-Tafilalet", 32.2670, -4.5000),
    ("Bejaad", "Béni Mellal-Khénifra", 32.7700, -6.3900),
    ("Ksar es-Seghir", "Tanger-Tétouan-Al Hoceïma", 35.8420, -5.5570),
    ("Imouzzer-Kendar", "Fès-Meknès", 33.7520, -5.7210),
    ("Demnate", "Béni Mellal-Khénifra", 31.7310, -7.0010),
    ("Karia Ba Mohamed", "Fès-Meknès", 34.3630, -5.2070),
    ("Ouled Berhil", "Souss-Massa", 30.6530, -8.4700),
    ("El Ksiba", "Béni Mellal-Khénifra", 32.5700, -6.0300),
    ("Al Aaroui", "Oriental", 35.0100, -3.0300),
    ("Belfaa", "Souss-Massa", 30.0500, -9.4200),
    ("Sebt Gzoula", "Marrakech-Safi", 32.1330, -9.0830),
    ("Tamensourt", "Marrakech-Safi", 31.6200, -8.4200),
    ("Al Oioun Sidi Mellouk", "Oriental", 34.0500, -2.2200),
]


def normaliser_cle(v: str) -> str:
    """Normalisation identique à prepare_data.normaliser_ville (clé de jointure)."""
    v = str(v).strip().lower()
    v = unicodedata.normalize("NFKD", v)
    v = "".join(c for c in v if not unicodedata.combining(c))
    v = re.sub(r"[’'\"]", "'", v)
    v = re.sub(r"[\s\-]+", "_", v)
    v = re.sub(r"_+", "_", v).strip("_")
    return v


def construire_reference() -> pd.DataFrame:
    rows = []
    seen = set()
    for ville, region, lat, lon in VILLES:
        cle = normaliser_cle(ville)
        if cle in seen:
            continue
        seen.add(cle)
        rows.append({
            "ville_norm": cle,
            "ville": ville,
            "region": region,
            "latitude": round(float(lat), 5),
            "longitude": round(float(lon), 5),
        })
    return pd.DataFrame(rows)


def main():
    ref = construire_reference()
    OUT_REF.parent.mkdir(parents=True, exist_ok=True)
    OUT_APP.parent.mkdir(parents=True, exist_ok=True)
    ref.to_csv(OUT_REF, index=False, encoding="utf-8")
    ref.to_csv(OUT_APP, index=False, encoding="utf-8")

    # Mesure de couverture réelle sur le jeu structuré (aucune estimation).
    df = pd.read_csv(ROOT / CFG["data"]["processed_file"], usecols=["ville", "region"])
    df["ville_norm"] = df["ville"].map(normaliser_cle)
    cle_ref = set(ref["ville_norm"])
    couvert = df["ville_norm"].isin(cle_ref)
    report = {
        "villes_reference": int(len(ref)),
        "villes_jeu": int(df["ville"].nunique()),
        "lignes_jeu": int(len(df)),
        "lignes_geocodees": int(couvert.sum()),
        "couverture_lignes_pct": round(float(couvert.mean() * 100), 2),
        "villes_geocodees": int(df.loc[couvert, "ville"].nunique()),
        "villes_non_geocodees": sorted(df.loc[~couvert, "ville"].dropna().unique().tolist())[:80],
        "methode": "jointure sur clé normalisée ; villes inconnues agrégées au centroïde de région",
    }
    OUT_REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "villes_non_geocodees"}, ensure_ascii=False, indent=2))
    print(f"Référentiel écrit : {OUT_REF} ({len(ref)} villes)")


if __name__ == "__main__":
    main()
