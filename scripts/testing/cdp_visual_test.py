"""Tests visuels et de flux de l'application V3 via Chromium/CDP (sans Playwright/Selenium).

Lance un navigateur Chromium (Brave, Chrome, Edge ou Chromium) en mode headless avec
un port de débogage distant, se connecte au protocole CDP (WebSocket, paquet
`websockets`), parcourt les 7 pages de l'application Streamlit, vérifie :

  - aucune exception Streamlit ([data-testid="stException"]) ni erreur JS ;
  - le design system (app.css) est appliqué (fond sombre, police Manrope, SVG data URI) ;
  - les graphiques Plotly sont rendus (.js-plotly-plot) ;
  - les cartes Leaflet / Leaflet.markercluster (iframe HTML) sont chargées :
    12 polygones pour la choroplèthe, clusters + marqueurs pour les points de vente ;
  - le parcours d'estimation : clic sur « Estimer le prix » -> carte résultat + intervalle 80 %.

Captures d'écran : reports/visual/<page>.png (+ mobile_accueil.png, estimation_resultat.png).
Rapport JSON : reports/visual/cdp_report.json.

Prérequis : serveur Streamlit démarré, ex. `streamlit run app/app.py --server.port 8501`.
Lancement : python scripts/testing/cdp_visual_test.py [--base-url http://127.0.0.1:8501]
"""

from __future__ import annotations

import argparse
import asyncio
import base64
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

import websockets

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "reports" / "visual"
OUT_DIR.mkdir(parents=True, exist_ok=True)

# (nom, url_path, texte attendu dans la page, besoin d'une carte Leaflet ?, nb min de graphiques Plotly)
PAGES = [
    ("accueil", "", "Estimez le prix d'une voiture d'occasion au", None, 3),
    ("estimation", "estimation", "Estimer le prix d'un véhicule d'occasion", None, 0),
    ("carte_regionale", "carte-regionale", "Carte choroplèthe du prix médian par région", "choropleth", 1),
    ("points_de_vente", "points-de-vente", "Carte des points de vente", "cluster", 0),
    ("modele", "modele", "Modèle, protocole et interprétation", None, 4),
    ("donnees", "donnees", "Jeu de données structuré et qualité", None, 3),
    ("methodologie", "methodologie", "Méthodologie CRISP-DM et architecture technique", None, 0),
]

BROWSER_CANDIDATES = [
    os.getenv("CHROME_PATH", ""),
    os.getenv("BRAVE_PATH", ""),
    r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe",
    r"C:\Program Files (x86)\BraveSoftware\Brave-Browser\Application\brave.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    "/usr/bin/chromium", "/usr/bin/chromium-browser", "/usr/bin/google-chrome",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
]


def find_browser() -> str:
    for c in BROWSER_CANDIDATES:
        if c and Path(c).is_file():
            return c
    for name in ("brave", "brave-browser", "google-chrome", "chromium", "chromium-browser", "msedge"):
        p = shutil.which(name)
        if p:
            return p
    raise FileNotFoundError("Aucun navigateur Chromium trouvé (définir CHROME_PATH ou BRAVE_PATH).")


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def http_json(url: str, timeout: float = 3.0):
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def http_ok(url: str, timeout: float = 3.0) -> bool:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return r.status == 200
    except Exception:
        return False


class CDP:
    """Client CDP minimal (flatten sessions) au-dessus d'une WebSocket."""

    def __init__(self, ws):
        self.ws = ws
        self._id = 0
        self.events: list[dict] = []

    async def send(self, method: str, params: dict | None = None, session: str | None = None,
                   timeout: float = 40.0) -> dict:
        self._id += 1
        mid = self._id
        msg = {"id": mid, "method": method}
        if params:
            msg["params"] = params
        if session:
            msg["sessionId"] = session
        await self.ws.send(json.dumps(msg))
        deadline = time.monotonic() + timeout
        while True:
            left = deadline - time.monotonic()
            if left <= 0:
                raise TimeoutError(f"CDP timeout sur {method}")
            raw = await asyncio.wait_for(self.ws.recv(), timeout=left)
            data = json.loads(raw)
            if data.get("id") == mid:
                if "error" in data:
                    raise RuntimeError(f"CDP {method} : {data['error']}")
                return data.get("result", {})
            if "method" in data:
                self.events.append(data)

    def drain(self, method: str | None = None) -> list[dict]:
        out = [e for e in self.events if method is None or e.get("method") == method]
        self.events = [e for e in self.events if not (method is None or e.get("method") == method)]
        return out

    async def evaluate(self, session: str, expr: str, timeout: float = 40.0):
        r = await self.send("Runtime.evaluate", {
            "expression": expr, "returnByValue": True, "awaitPromise": True, "userGesture": True,
        }, session=session, timeout=timeout)
        if "exceptionDetails" in r:
            raise RuntimeError("JS evaluate : " + json.dumps(r["exceptionDetails"])[:400])
        return r.get("result", {}).get("value")

    async def wait_for(self, session: str, expr: str, timeout: float = 45.0, interval: float = 0.4):
        """Répète expr jusqu'à ce que la valeur JS soit « truthy »."""
        deadline = time.monotonic() + timeout
        last = None
        while time.monotonic() < deadline:
            try:
                last = await self.evaluate(session, expr)
                if last:
                    return last
            except Exception as exc:  # page en cours de navigation
                last = f"err: {exc}"
            await asyncio.sleep(interval)
        raise TimeoutError(f"Condition non atteinte en {timeout:.0f}s : {expr[:120]} (dernier={last!r})")

    async def screenshot(self, session: str, path: Path, full_page: bool = False) -> None:
        params = {"format": "png", "captureBeyondViewport": full_page}
        if full_page:
            metrics = await self.send("Page.getLayoutMetrics", session=session)
            size = metrics.get("cssContentSize") or metrics.get("contentSize")
            params["clip"] = {"x": 0, "y": 0, "width": size["width"],
                              "height": min(size["height"], 4000), "scale": 1}
        r = await self.send("Page.captureScreenshot", params, session=session, timeout=60)
        path.write_bytes(base64.b64decode(r["data"]))


STATE_JS = """
(() => {
  const txt = document.body ? document.body.innerText : "";
  const exc = [...document.querySelectorAll('[data-testid="stException"]')].map(e => e.innerText.slice(0, 300));
  const status = document.querySelector('[data-testid="stStatusWidget"]');
  const appEl = document.querySelector('.stApp') || document.querySelector('[data-testid="stAppViewContainer"]') || document.body;
  const cs = getComputedStyle(appEl);
  const bgImg = cs.backgroundImage || "";
  return {
    ready: document.readyState,
    exc,
    running: !!status && /running|running\\.\\.\\./i.test(status.innerText || "") || !!document.querySelector('[data-testid="stSkeleton"]'),
    marker: txt.includes(%s),
    plotly: document.querySelectorAll('.js-plotly-plot').length,
    svgDataUri: document.querySelectorAll('img[src^="data:image/svg+xml"]').length,
    iframes: document.querySelectorAll('iframe').length,
    bg: getComputedStyle(document.body).backgroundColor + ' | ' + cs.backgroundColor + ' | ' + bgImg.slice(0, 80),
    font: cs.fontFamily || getComputedStyle(document.body).fontFamily,
    title: document.title,
  };
})()
"""

MAP_JS = """
(() => {
  const out = [];
  document.querySelectorAll('iframe').forEach(f => {
    try {
      const d = f.contentDocument;
      if (!d) { out.push({accessible: false}); return; }
      const err = d.querySelector('.load-error');
      out.push({
        accessible: true,
        leaflet: !!d.querySelector('.leaflet-container'),
        regions: d.querySelectorAll('path.leaflet-interactive').length,
        markers: d.querySelectorAll('.leaflet-marker-icon').length,
        clusters: d.querySelectorAll('.cluster').length,
        pins: d.querySelectorAll('.pin').length,
        legendRows: d.querySelectorAll('#legend .legend-row').length,
        topbar: (d.querySelector('.map-topbar') || {}).innerText || '',
        error: err ? err.innerText : null,
      });
    } catch (e) { out.push({accessible: false, error: String(e)}); }
  });
  return out;
})()
"""

ESTIMATE_CLICK_JS = """
(() => {
  const b = [...document.querySelectorAll('button')].find(x => (x.innerText || '').includes('Estimer le prix'));
  if (!b) return false;
  b.click();
  return true;
})()
"""

RESULT_JS = """
(() => {
  const r = document.querySelector('.fg-result');
  if (!r) return null;
  return {
    text: r.innerText.slice(0, 500),
    number: (r.querySelector('.fg-result-number') || {}).innerText || '',
    unit: (r.querySelector('.fg-result-unit') || {}).innerText || '',
    range: (r.querySelector('.fg-result-range') || {}).innerText || '',
    plotly: document.querySelectorAll('.js-plotly-plot').length,
    tables: document.querySelectorAll('[data-testid="stDataFrame"]').length,
  };
})()
"""


async def run(base_url: str, headless: bool = True, screenshots: bool = True) -> dict:
    browser_path = find_browser()
    port = free_port()
    profile = tempfile.mkdtemp(prefix="capstone_cdp_")
    args = [
        browser_path,
        f"--remote-debugging-port={port}",
        f"--user-data-dir={profile}",
        "--no-first-run", "--no-default-browser-check", "--disable-extensions",
        "--disable-background-networking", "--disable-sync", "--disable-translate",
        "--hide-scrollbars", "--mute-audio", "--window-size=1440,950",
        "about:blank",
    ]
    if headless:
        args.insert(1, "--headless=new")
        args.insert(2, "--disable-gpu")
    proc = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    report: dict = {"base_url": base_url, "browser": browser_path, "pages": {}, "checks": {},
                    "ok": True, "started": time.strftime("%Y-%m-%d %H:%M:%S")}
    try:
        # Attendre le port CDP
        deadline = time.monotonic() + 25
        version = None
        while time.monotonic() < deadline:
            try:
                version = http_json(f"http://127.0.0.1:{port}/json/version", timeout=1.5)
                break
            except Exception:
                await asyncio.sleep(0.4)
        if not version:
            raise RuntimeError("Le navigateur n'a pas exposé son port CDP.")
        report["browser_version"] = version.get("Browser")

        async with websockets.connect(version["webSocketDebuggerUrl"], max_size=None) as ws:
            cdp = CDP(ws)
            target = await cdp.send("Target.createTarget", {"url": "about:blank"})
            sid = (await cdp.send("Target.attachToTarget", {"targetId": target["targetId"], "flatten": True}))["sessionId"]
            for domain in ("Page", "Runtime", "Log"):
                await cdp.send(f"{domain}.enable", session=sid)
            await cdp.send("Emulation.setDeviceMetricsOverride",
                           {"width": 1440, "height": 950, "deviceScaleFactor": 1, "mobile": False}, session=sid)

            for name, url_path, marker, map_kind, plotly_min in PAGES:
                t0 = time.monotonic()
                url = f"{base_url.rstrip('/')}/{url_path}" if url_path else f"{base_url.rstrip('/')}/"
                await cdp.send("Page.navigate", {"url": url}, session=sid)
                await asyncio.sleep(0.8)
                state = await cdp.wait_for(
                    sid,
                    "(() => { const s = " + (STATE_JS % json.dumps(marker)) + "; "
                    "return (s.exc.length || (s.marker && !s.running)) ? s : null; })()",
                    timeout=60,
                )
                # attendre le rendu des graphiques Plotly attendus sur la page
                if plotly_min:
                    try:
                        await cdp.wait_for(
                            sid, f"document.querySelectorAll('.js-plotly-plot').length >= {plotly_min}",
                            timeout=25)
                    except TimeoutError:
                        pass
                # laisser Leaflet / polices se stabiliser
                await asyncio.sleep(1.8)
                state = await cdp.evaluate(sid, STATE_JS % json.dumps(marker))
                js_errors = [e["params"]["exceptionDetails"].get("text", "")
                             for e in cdp.drain("Runtime.exceptionThrown")]
                # V3 (audit A2) : conserver l'URL pour pouvoir exclure le favicon 404
                log_errors = []
                for e in cdp.drain("Log.entryAdded"):
                    ent = e["params"]["entry"]
                    if ent.get("level") == "error":
                        url_err = ent.get("url") or ""
                        log_errors.append(f"{ent.get('text')}" + (f" [{url_err}]" if url_err else ""))

                page = {
                    "url": url, "title": state["title"], "exception": state["exc"],
                    "js_errors": js_errors, "log_errors": log_errors,
                    "plotly_charts": state["plotly"], "svg_data_uri": state["svgDataUri"],
                    "iframes": state["iframes"], "background": state["bg"], "font": state["font"],
                    "marker_ok": bool(state["marker"]),
                }
                if map_kind:
                    # l'iframe Leaflet peut se monter après les graphiques Plotly : attendre son rendu
                    try:
                        await cdp.wait_for(
                            sid,
                            "(() => { const m = " + MAP_JS + "; "
                            "return (m.length && m[0].accessible && (m[0].error || "
                            "(m[0].leaflet && (m[0].regions > 0 || m[0].markers > 0)))) ? m : null; })()",
                            timeout=20)
                    except TimeoutError:
                        pass
                    maps = await cdp.evaluate(sid, MAP_JS)
                    page["maps"] = maps
                if name == "estimation":
                    await cdp.screenshot(sid, OUT_DIR / "estimation.png") if screenshots else None
                    # le bouton doit être monté et le websocket Streamlit connecté avant le clic
                    try:
                        await cdp.wait_for(
                            sid,
                            "!![...document.querySelectorAll('button')].find(x => (x.innerText || '').includes('Estimer le prix'))",
                            timeout=20)
                    except TimeoutError:
                        pass
                    await asyncio.sleep(1.5)
                    result = None
                    clicked = False
                    for _ in range(3):  # le premier clic peut tomber avant l'attache des handlers Streamlit
                        clicked = bool(await cdp.evaluate(sid, ESTIMATE_CLICK_JS)) or clicked
                        if not clicked:
                            await asyncio.sleep(1.0)
                            continue
                        try:
                            result = await cdp.wait_for(sid, RESULT_JS, timeout=20)
                            if result:
                                break
                        except TimeoutError:
                            await asyncio.sleep(1.0)
                    await asyncio.sleep(1.5)
                    if result:
                        result = await cdp.evaluate(sid, RESULT_JS) or result
                    page["estimation_flow"] = {"clicked": bool(clicked), "result": result}
                    if screenshots:
                        await cdp.screenshot(sid, OUT_DIR / "estimation_resultat.png", full_page=True)
                elif screenshots:
                    await cdp.screenshot(sid, OUT_DIR / f"{name}.png",
                                         full_page=(name in ("accueil", "methodologie")))
                page["seconds"] = round(time.monotonic() - t0, 1)
                report["pages"][name] = page

            # ---- Captures mobiles (viewport 390x844) ----
            if screenshots:
                await cdp.send("Emulation.setDeviceMetricsOverride",
                               {"width": 390, "height": 844, "deviceScaleFactor": 2, "mobile": True}, session=sid)
                await cdp.send("Page.navigate", {"url": f"{base_url.rstrip('/')}/"}, session=sid)
                await asyncio.sleep(0.8)
                await cdp.wait_for(sid, "(() => { const s = " + (STATE_JS % json.dumps(PAGES[0][2])) +
                                   "; return (s.marker && !s.running) ? s : null; })()", timeout=60)
                await asyncio.sleep(1.5)
                await cdp.screenshot(sid, OUT_DIR / "mobile_accueil.png")
                mobile_state = await cdp.evaluate(sid, STATE_JS % json.dumps(PAGES[0][2]))
                report["checks"]["mobile_accueil"] = {"marker_ok": bool(mobile_state["marker"]),
                                                      "exception": mobile_state["exc"]}

            # ---- Agrégation des vérifications ----
            chk = report["checks"]
            pages = report["pages"]
            chk["toutes_pages_sans_exception"] = all(not p["exception"] for p in pages.values())
            chk["aucune_erreur_js"] = all(not p["js_errors"] for p in pages.values())
            # V3 (audit A2) : toute erreur console (statut HTTP >= 400, exception) fait échouer le test,
            # sauf le favicon (absent du projet, sans effet fonctionnel).
            erreurs_console = [
                f"{name}: {msg}" for name, p in pages.items() for msg in p["log_errors"]
                if "favicon" not in msg.lower()
            ]
            chk["aucune_erreur_console"] = not erreurs_console
            report["console_errors"] = erreurs_console
            chk["marqueurs_presents"] = all(p["marker_ok"] for p in pages.values())
            chk["design_sombre_applique"] = all("rgb(11, 14, 20)" in p["background"] for p in pages.values())
            chk["police_manrope"] = all("Manrope" in p["font"] for p in pages.values())
            chk["svg_data_uri_presents"] = all(p["svg_data_uri"] > 0 for p in pages.values())
            chk["graphiques_plotly"] = (pages["accueil"]["plotly_charts"] >= 3
                                        and pages["modele"]["plotly_charts"] >= 4
                                        and pages["donnees"]["plotly_charts"] >= 3
                                        and pages["carte_regionale"]["plotly_charts"] >= 1)

            chor = pages["carte_regionale"].get("maps", [])
            chk["choroplethe_12_regions"] = bool(chor) and chor[0].get("accessible") and \
                chor[0].get("leaflet") and chor[0].get("regions") == 12 and not chor[0].get("error")
            clus = pages["points_de_vente"].get("maps", [])
            chk["points_de_vente_markercluster"] = bool(clus) and clus[0].get("accessible") and \
                clus[0].get("leaflet") and clus[0].get("markers", 0) > 0 and \
                (clus[0].get("clusters", 0) + clus[0].get("pins", 0)) > 0 and not clus[0].get("error")

            est = pages["estimation"].get("estimation_flow", {})
            res = est.get("result") or {}
            chk["parcours_estimation"] = bool(est.get("clicked")) and bool(res.get("text")) and \
                "Intervalle de prédiction 80 %" in res.get("text", "") and bool(res.get("number"))

            chk["ok"] = all(v is True for k, v in chk.items() if isinstance(v, bool) and k != "ok")
            report["ok"] = chk["ok"]
            report["log_errors_total"] = sum(len(p["log_errors"]) for p in pages.values())
    finally:
        try:
            proc.terminate()
            proc.wait(timeout=8)
        except Exception:
            proc.kill()
        shutil.rmtree(profile, ignore_errors=True)
    report["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
    return report


def main() -> int:
    ap = argparse.ArgumentParser(description="Tests visuels/flux Chromium/CDP de l'app V3")
    ap.add_argument("--base-url", default=os.getenv("APP_URL", "http://127.0.0.1:8501"))
    ap.add_argument("--no-screenshots", action="store_true")
    ap.add_argument("--headed", action="store_true", help="navigateur visible (débogage)")
    args = ap.parse_args()

    health = args.base_url.rstrip("/") + "/_stcore/health"
    if not http_ok(health):
        print(f"[ERREUR] Serveur Streamlit injoignable ({health}).")
        print("         Démarrez-le d'abord :  streamlit run app/app.py --server.port 8501")
        return 2

    report = asyncio.run(run(args.base_url, headless=not args.headed, screenshots=not args.no_screenshots))
    (OUT_DIR / "cdp_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")

    print(f"Navigateur : {report.get('browser_version')}  |  {report['base_url']}")
    for name, p in report["pages"].items():
        flag = "OK " if (not p["exception"] and p["marker_ok"]) else "KO "
        extra = ""
        if p.get("maps"):
            m = p["maps"][0]
            extra = f" | carte: leaflet={m.get('leaflet')} régions={m.get('regions')} marqueurs={m.get('markers')} clusters={m.get('clusters')} pins={m.get('pins')}"
        if p.get("estimation_flow"):
            r = (p["estimation_flow"].get("result") or {})
            extra = f" | estimation: {r.get('number', '—')} {r.get('unit', '')} · {r.get('range', '')[:60]}"
        print(f"  {flag}{name:<18} {p['seconds']:>5.1f}s  plotly={p['plotly_charts']} iframes={p['iframes']} svg={p['svg_data_uri']}{extra}")
        for e in p["exception"]:
            print("       exception:", e[:200].replace("\n", " "))
        for e in p["js_errors"]:
            print("       js error :", e[:200])
    print("Vérifications :")
    for k, v in report["checks"].items():
        print(f"  {'OK ' if v else 'KO '}{k}")
    print("Captures :", OUT_DIR)
    print("RÉSULTAT :", "SUCCÈS" if report["ok"] else "ÉCHEC")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
