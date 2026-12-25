"""
Scraping des annonces voitures d'occasion sur Avito Maroc.
- Source : pages de listing https://www.avito.ma/fr/maroc/voitures_d_occasion?o=<page>
- Donnees extraites depuis le JSON embarque (__NEXT_DATA__) : rapide, pas de visite page par page.
- Idempotent / reprise : sauvegarde par lots (checkpoints), reprend a la derniere page traitee.
- Aucune donnee synthetique : seules les annonces reellement scrapees sont conservees.

V3 (corrections d'audit) :
- parametres lus dans config.yaml (section scraping + data.raw_dir / data.scrape_log) ;
- journal fichier data/raw/scrape.log (une ligne par page : statut, nb annonces, duree, erreur) ;
- 3 tentatives avec backoff exponentiel par page, pages en echec tracees dans le log
  et dans le checkpoint (pages_en_echec), jamais sautees en silence ;
- dedoublonnage par id_annonce avant ecriture d'un lot ;
- horodatage UTC explicite (datetime.now(timezone.utc)), User-Agent honnete.

Champs extraits :
  id_annonce, sujet, prix_mad, annee, kilometrage, boite_vitesses, energie,
  ville, lien, marque (parse sujet), modele (parse sujet)
- date_annonce (texte relatif « il y a 1 heure », inexploitable) n'est plus ecrite (audit B4)
"""

import argparse
import json
import logging
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from common import PROJECT_ROOT, load_config  # noqa: E402

CFG = load_config()
_SCRAPING = CFG.get("scraping", {})
_DATA = CFG.get("data", {})

BASE_URL = _SCRAPING.get("base_url", "https://www.avito.ma/fr/maroc/voitures_d_occasion")
RAW_DIR = str(PROJECT_ROOT / _DATA.get("raw_dir", "data/raw"))
CHECKPOINT_FILE = str(PROJECT_ROOT / _DATA.get("checkpoint_file", "data/raw/_checkpoint.json"))
SCRAPE_LOG = str(PROJECT_ROOT / _DATA.get("scrape_log", "data/raw/scrape.log"))
LOT_SIZE = int(_SCRAPING.get("lot_size", 200))            # annonces par fichier de lot
REQUEST_TIMEOUT = int(_SCRAPING.get("request_timeout", 30))
SLEEP_BETWEEN_PAGES = float(_SCRAPING.get("sleep_between_pages", 1.0))  # politesse anti-bot
MAX_PAGES = int(_SCRAPING.get("max_pages", 5000))          # securite : arret automatique
MAX_RETRIES = int(_SCRAPING.get("max_retries", 3))
BACKOFF_BASE = float(_SCRAPING.get("backoff_base_seconds", 5.0))
# User-Agent honnete : identifie le script (l'usurpation d'un UA Chrome contredisait la doc).
USER_AGENT = _SCRAPING.get("user_agent", "AutoValueMA-Capstone/3.0 (projet academique EHTP; scraping a but pedagogique)")

# Regex extraction marque / modele depuis le sujet (ex: "BMW X3 Pack M presque neuve")
MARQUE_MODELE_RE = re.compile(r"^([A-Za-z0-9À-ÿ\-]+)\s+(.+)$")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[logging.StreamHandler()]
)
log = logging.getLogger("scrape_avito")


# ============================ Utils ============================
def ensure_dirs():
    os.makedirs(RAW_DIR, exist_ok=True)
    os.makedirs(os.path.dirname(SCRAPE_LOG), exist_ok=True)


def _attach_file_logger():
    """Ajoute le handler fichier (scrape.log) une seule fois."""
    if not any(isinstance(h, logging.FileHandler) and
               os.path.abspath(getattr(h, "baseFilename", "")) == os.path.abspath(SCRAPE_LOG)
               for h in log.handlers):
        fh = logging.FileHandler(SCRAPE_LOG, encoding="utf-8")
        fh.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(message)s"))
        log.addHandler(fh)


def load_checkpoint():
    if os.path.exists(CHECKPOINT_FILE):
        with open(CHECKPOINT_FILE, "r", encoding="utf-8") as f:
            cp = json.load(f)
        cp.setdefault("pages_en_echec", [])
        return cp
    return {"last_page": 0, "total_annonces": 0, "lots": 0, "pages_en_echec": []}


def save_checkpoint(state):
    with open(CHECKPOINT_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2, default=str)


def lot_path(lot_idx):
    return os.path.join(RAW_DIR, f"lot_{lot_idx:04d}.csv")


def parse_subject(subject):
    """Extrait marque et modele depuis le sujet de l'annonce."""
    if not subject:
        return None, None
    s = subject.strip()
    m = MARQUE_MODELE_RE.match(s)
    if m:
        return m.group(1).strip(), m.group(2).strip()
    return s, None


def extract_annonce(a):
    """Transforme une annonce brute JSON en dictionnaire plat."""
    params = a.get("params", {}) or {}
    secondary = params.get("secondary", []) or []
    params_map = {p.get("key"): p for p in secondary if isinstance(p, dict)}

    def val(key):
        p = params_map.get(key, {})
        return p.get("value")

    marque, modele = parse_subject(a.get("subject"))

    return {
        "id_annonce": a.get("listId") or a.get("id"),
        "sujet": a.get("subject"),
        "marque": marque,
        "modele": modele,
        "prix_mad": (a.get("price") or {}).get("value"),
        "annee": val("regdate"),
        "kilometrage": val("mileage_exact"),
        "boite_vitesses": val("bv"),
        "energie": val("fuel"),
        "ville": a.get("location"),
        "city_id": a.get("cityId"),
        "area_id": a.get("areaId"),
        "lien": a.get("href"),
        "date_collecte": datetime.now(timezone.utc).isoformat(),
    }


def parse_next_data(html, page=None):
    """Extrait la liste des annonces depuis le HTML (JSON __NEXT_DATA__)."""
    m = re.search(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>',
                  html, re.S)
    if not m:
        log.warning(f"Page {page}: pas de __NEXT_DATA__ trouve")
        return [], False

    data = json.loads(m.group(1))
    try:
        ads = data["props"]["pageProps"]["componentProps"]["ads"]["ads"]
    except (KeyError, TypeError):
        try:
            ads = (data["props"]["pageProps"]["componentProps"]
                   ["facetedSearchResponse"]["ads"]["ads"])
        except (KeyError, TypeError):
            log.warning(f"Page {page}: structure des annonces introuvable")
            return [], False

    annonces = [extract_annonce(a) for a in ads]
    # filtre les annonces sans id (inutilisables)
    annonces = [a for a in annonces if a["id_annonce"]]
    has_next = len(ads) > 0
    return annonces, has_next


def fetch_page(page, session=None):
    """Recupere une page de listing (3 tentatives, backoff) -> (annonces, has_next)."""
    url = f"{BASE_URL}?o={page}" if page > 1 else BASE_URL
    http = session or requests
    last_exc = None
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            resp = http.get(url, timeout=REQUEST_TIMEOUT, headers={"User-Agent": USER_AGENT})
            resp.raise_for_status()
            return parse_next_data(resp.text, page=page)
        except Exception as exc:  # reseau / HTTP / JSON
            last_exc = exc
            if attempt < MAX_RETRIES:
                delay = BACKOFF_BASE * (2 ** (attempt - 1))
                log.warning(f"Page {page}: tentative {attempt}/{MAX_RETRIES} en echec ({exc}); "
                            f"nouvel essai dans {delay:.0f}s")
                time.sleep(delay)
    raise RuntimeError(f"Page {page}: echec apres {MAX_RETRIES} tentatives ({last_exc})")


def dedup_annonces(annonces):
    """Dedoublonne par id_annonce en conservant la premiere occurrence."""
    vus, out = set(), []
    for a in annonces:
        aid = a.get("id_annonce")
        if aid in vus:
            continue
        vus.add(aid)
        out.append(a)
    return out


def save_lot(annonces, lot_idx):
    import pandas as pd
    annonces = dedup_annonces(annonces)
    df = pd.DataFrame(annonces)
    path = lot_path(lot_idx)
    df.to_csv(path, index=False, encoding="utf-8")
    return path, len(df)


# ============================ Main ============================
def main(max_annonces=None):
    ensure_dirs()
    _attach_file_logger()
    cp = load_checkpoint()
    start_page = cp["last_page"] + 1
    total = cp["total_annonces"]
    lot_idx = cp["lots"]
    pages_done = cp["last_page"]
    pages_en_echec = set(cp.get("pages_en_echec", []))

    log.info(f"Demarrage scraping. Reprise a la page {start_page}. "
             f"Total deja collecte: {total}. Lots: {lot_idx}")

    lot_buffer = []
    page = start_page
    consecutive_empty = 0

    while page <= MAX_PAGES:
        t0 = time.time()
        try:
            annonces, has_next = fetch_page(page)
            log.info(f"PAGE {page} | statut=ok | nb={len(annonces)} | duree={time.time() - t0:.1f}s")
        except Exception as e:
            log.error(f"PAGE {page} | statut=echec | duree={time.time() - t0:.1f}s | erreur={e}")
            pages_en_echec.add(page)
            cp.update({"pages_en_echec": sorted(pages_en_echec)})
            save_checkpoint(cp)
            page += 1
            time.sleep(SLEEP_BETWEEN_PAGES)
            continue

        if not annonces:
            consecutive_empty += 1
            log.warning(f"PAGE {page} | statut=vide | vide_consecutive={consecutive_empty}")
            if consecutive_empty >= 3:
                log.info("Arret : 3 pages vides consecutives. Fin de collecte.")
                break
            page += 1
            time.sleep(SLEEP_BETWEEN_PAGES)
            continue

        consecutive_empty = 0
        lot_buffer.extend(annonces)
        total += len(annonces)
        pages_done = page

        # Sauvegarde par lot (dedoublonnee par id_annonce)
        while len(lot_buffer) >= LOT_SIZE:
            lot_to_save = dedup_annonces(lot_buffer[:LOT_SIZE])
            lot_buffer = lot_buffer[LOT_SIZE:]
            lot_idx += 1
            path, n = save_lot(lot_to_save, lot_idx)
            cp.update({"last_page": pages_done, "total_annonces": total, "lots": lot_idx,
                       "pages_en_echec": sorted(pages_en_echec)})
            save_checkpoint(cp)
            log.info(f"Lot {lot_idx} sauvegarde : {path} ({n} annonces)")

        if max_annonces and total >= max_annonces:
            if lot_buffer:
                lot_idx += 1
                path, n = save_lot(lot_buffer, lot_idx)
                lot_buffer = []
                cp.update({"last_page": pages_done, "total_annonces": total, "lots": lot_idx,
                           "pages_en_echec": sorted(pages_en_echec)})
                save_checkpoint(cp)
                log.info(f"Lot final {lot_idx} sauvegarde : {path} ({n} annonces)")
            log.info(f"Objectif {max_annonces} atteints. Arret.")
            break

        if not has_next:
            log.info("Plus d'annonces sur cette page. Fin de collecte.")
            break

        page += 1
        time.sleep(SLEEP_BETWEEN_PAGES)

    if lot_buffer:
        lot_idx += 1
        path, n = save_lot(lot_buffer, lot_idx)
        cp.update({"last_page": pages_done, "total_annonces": total, "lots": lot_idx,
                   "pages_en_echec": sorted(pages_en_echec)})
        save_checkpoint(cp)
        log.info(f"Lot partiel final {lot_idx} sauvegarde : {path} ({n} annonces)")

    log.info(f"Scraping termine. Total collecte: {total} annonces sur {pages_done} pages, "
             f"{lot_idx} lots, {len(pages_en_echec)} page(s) en echec.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--max", type=int, default=None,
                        help="Nombre max d'annonces a collecter")
    args = parser.parse_args()
    main(max_annonces=args.max)
