#!/bin/bash
# Surveillance de la collecte Avito : verifie toutes les 5 minutes (300s)
# Lancement : nohup scripts/scraping/watch_collecte.sh &
# Arret automatique quand le scraper s'arrete ou que 50 000 annonces sont atteintes

# Racine du projet deduite de l'emplacement du script (plus de chemin en dur).
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT" || exit 1
LOG="data/raw/watch_collecte.log"
OBJECTIF=50000

echo "=== Demarrage surveillance collecte ($(date)) ===" >> "$LOG"
echo "Objectif : $OBJECTIF annonces. Verification toutes les 5 min." >> "$LOG"

while true; do
  if ! pgrep -f "scrape_avito.py" > /dev/null 2>&1; then
    echo "[$(date)] SCRAPER ARRETE. Fin de la collecte." >> "$LOG"
    break
  fi

  if [ -f data/raw/_checkpoint.json ]; then
    TOTAL=$(python -c "import json; print(json.load(open('data/raw/_checkpoint.json'))['total_annonces'])" 2>/dev/null)
    PAGE=$(python -c "import json; print(json.load(open('data/raw/_checkpoint.json'))['last_page'])" 2>/dev/null)
    LOTS=$(python -c "import json; print(json.load(open('data/raw/_checkpoint.json'))['lots'])" 2>/dev/null)
    echo "[$(date)] Annonces: $TOTAL | Page: $PAGE | Lots: $LOTS" >> "$LOG"

    if [ -n "$TOTAL" ] && [ "$TOTAL" -ge "$OBJECTIF" ]; then
      echo "[$(date)] OBJECTIF $OBJECTIF ATTEINT ($TOTAL annonces)." >> "$LOG"
      break
    fi
  else
    echo "[$(date)] Checkpoint pas encore present." >> "$LOG"
  fi

  sleep 300
done

echo "[$(date)] Fin de la surveillance." >> "$LOG"
