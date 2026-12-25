# Rapport de collecte des données — V4.0 (25/12/2026)

**Projet :** Estimation des prix des voitures d'occasion au Maroc (Avito) · **Cible :** prix en MAD
**Méthodologie :** collecte des données (Data Collection) · **Jeu courant :** 50 023 lignes brutes, 252 lots, 48 416 annonces uniques, **36 258 lignes structurées × 18 colonnes**.

## 1. Source et mode de collecte

| Élément | Valeur |
|---|---|
| Source | Avito Maroc — annonces publiques « Voitures d'occasion » |
| URL | `https://www.avito.ma/fr/maroc/voitures_d_occasion?o=<page>` (dans `config.yaml` → `scraping.base_url`) |
| Méthode | Web scraping des pages de listing (HTML + JSON embarqué `__NEXT_DATA__`) |
| Outils | Python `requests`, `re`, `json`, `pandas` |
| User-Agent | **Identifiant le script** : `AutoValueMA-Capstone/3.0 (projet academique EHTP; scraping a but pedagogique)` (`config.yaml` → `scraping.user_agent`) |
| Throttling | `sleep_between_pages` = 1,0 s entre pages (`config.yaml`) |
| Robustesse | 3 tentatives par page avec backoff exponentiel (`max_retries`, `backoff_base_seconds`), page en échec tracée puis erreur explicite — aucune page sautée silencieusement |
| Journal | `data/raw/scrape.log` : une ligne par page (page, statut, nb annonces, durée, erreur éventuelle) |
| Déduplication | Par `id_annonce` avant écriture de chaque lot (`dedup_annonces`) |
| Lots bruts | `data/raw/lot_XXXX.csv` (lecture seule, jamais éditées à la main), 200 annonces par lot |
| Checkpoint | `data/raw/_checkpoint.json` (dernière page, total, lots, pages en échec) — reprise idempotente |

Les lots historiques (avant le correctif scraper du 17/12/2026) ne contenaient pas de `scrape.log` ; le script actuel l'écrit pour toute nouvelle collecte. Aucun nouveau scraping n'a été lancé dans cette passe (réseau non sollicité) : les tests du scraper utilisent des fixtures HTML simulées (`tests/test_scraper.py`).

## 2. Volumétrie et qualité de la collecte

- **50 023 lignes** brutes en **252 lots**, dont **48 416 `id_annonce` uniques** (1 607 lignes re-collectées, 1 identifiant avec deux prix différents — la première occurrence est conservée).
- Le seuil « 50 000 annonces » du sujet est atteint en lignes collectées ; en annonces uniques il ne l'est pas (48 416) : l'écart est explicite.
- `data/raw/all_annonces_brutes.csv` (13 Mo, 49 988 lignes, 48 415 ids) est une concaténation orpheline antérieure, non utilisée par le pipeline ; elle reste dans `data/raw/` (interdiction de modifier `data/raw/`) et est exclue du dépôt (`.gitignore`) ; à archiver par l'équipe.
- `date_annonce` (texte relatif « il y a 1 heure ») n'est plus écrite par le scraper (audit B4) ; elle reste présente dans les anciens lots et n'est pas utilisée dans le jeu structuré.

## 3. Annonces sans prix (23,2 %) — analyse (audit B1)

Script : `scripts/preprocessing/analyse_prix_manquants.py` → `reports/analyse_prix_manquants.json`.

- 11 214 annonces uniques sans prix ; les champs année, kilométrage et ville sont renseignés dans les mêmes proportions que pour les annonces avec prix (99,6–100 %).
- Part sans prix par ville : Rabat 32,6 %, Agadir 29,0 %, Casablanca 22,5 %, Tanger 22,3 %, Marrakech 22,1 %. Le manque n'est donc pas uniforme selon la ville ni selon le volume ; il est compatible avec un mécanisme **MAR** (manquant lié à des variables observées : ville/vendeur) plutôt qu'aléatoire (MCAR), et rien n'indique un MNAR sur des variables non observées.
- Aucun mécanisme de parsing n'est en cause (le champ `price` est absent du JSON source).
- Décision : cible non imputable → ces annonces sont exclues et comptées dans `reports/preparation_rapport.json` ; le biais de sélection est documenté ici.

## 4. Conformité et données personnelles

- **Téléphones** : les sujets d'annonces peuvent contenir un numéro. Tous les numéros marocains (`+212`/`0[5-7]…`) sont masqués (`[téléphone masqué]`) dans `prepare_data.py` avant toute analyse ; 151 lignes de lots modifiées en mémoire, **0 numéro restant** dans le jeu livré (contrôle `telephones_restants: 0` dans `reports/preparation_rapport.json`, test `tests/test_data.py::test_aucun_telephone_dans_les_textes`).
- Les colonnes `sujet` et `lien` restent dans le jeu livré (expurgées pour `sujet` ; `lien` est un chemin relatif d'annonce Avito) ; elles ne sont pas utilisées comme features.
- **CGU / robots.txt Avito** : non revérifiés lors de cette passe (aucune requête réseau) ; la collecte est présentée comme une collecte académique à but pédagogique, limitée en débit (1 s/page), sans contournement d'authentification. Ce point est une limite déclarative, pas une preuve juridique.

## 5. Limites

Prix affiché ≠ prix de transaction ; couverture géographique inégale (Casablanca-Settat 36,2 %) ; pagination historique instable (d'où les 1 607 doublons, désormais dédupliqués à l'écriture) ; pas de split temporel possible (dates relatives).
