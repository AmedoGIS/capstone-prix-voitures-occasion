"""Cartes interactives Leaflet (iframe HTML) : choroplèthe régionale et points de vente.

Les bibliothèques Leaflet 1.9.4 et Leaflet.markercluster 1.5.3 sont embarquées
(app/vendor/leaflet) et inlinées dans le document HTML rendu par st.iframe.
Les fonds de carte viennent d'Esri (World Dark Gray Canvas, tuiles publiques sans
clé API) ; si le réseau est coupé, les polygones et marqueurs restent visibles.
"""

from __future__ import annotations

import html
import json
from functools import lru_cache

import numpy as np

from .data import VENDOR_DIR

# --- palettes ---
_MEDIAN_COLORS = ["#3b2f14", "#7c5410", "#b45309", "#f59e0b", "#fde68a"]
_GAP_COLORS = ["#0e7490", "#06b6d4", "#334155", "#f59e0b", "#f43f5e"]
_COUNT_COLORS = ["#164e63", "#0e7490", "#0891b2", "#22d3ee", "#a5f3fc"]
_GAP_BREAKS = [-10.0, -2.0, 2.0, 10.0]
_GAP_LABELS = ["< −10 %", "−10 à −2 %", "−2 à +2 %", "+2 à +10 %", "> +10 %"]


@lru_cache(maxsize=1)
def _assets() -> dict:
    """Lit les actifs Leaflet embarqués (une seule fois par processus)."""
    def _read(name: str) -> str:
        return (VENDOR_DIR / name).read_text(encoding="utf-8")

    css = "\n".join([
        _read("leaflet.css"),
        _read("MarkerCluster.css"),
        _read("MarkerCluster.Default.css"),
    ])
    # Les images relatives des contrôles par défaut ne sont pas utilisées (divIcon).
    css = css.replace("url(images/", "url(data:image/gif;base64,R0lGODlhAQABAAAAACw=)")
    js = _read("leaflet.js") + "\n" + _read("leaflet.markercluster.js")
    return {"css": css, "js": js}


def _classes(values: list[float], metric: str) -> list[dict]:
    """Construit 5 classes de couleur (seuils quantiles pour prix/volume, fixes pour l'écart)."""
    if metric == "ecart_national_pct":
        colors, labels, maxs = _GAP_COLORS, _GAP_LABELS, _GAP_BREAKS + [None]
        return [{"color": c, "label": l, "max": m} for c, l, m in zip(colors, labels, maxs)]
    if metric == "nb_annonces":
        colors = _COUNT_COLORS
        fmt = lambda v: f"{v:,.0f}"
    else:
        colors = _MEDIAN_COLORS
        fmt = lambda v: f"{v:,.0f} MAD"
    vals = [float(v) for v in values if v is not None and not (isinstance(v, float) and np.isnan(v))]
    if not vals:
        return []
    qs = sorted(set(float(q) for q in np.quantile(vals, [0.2, 0.4, 0.6, 0.8])))
    while len(qs) < 4:
        qs = [q for q in vals]
        break
    if len(qs) == 4:
        labels = [f"≤ {fmt(qs[0])}"] + [f"{fmt(qs[i])} – {fmt(qs[i + 1])}" for i in range(3)] + [f"> {fmt(qs[3])}"]
        maxs = qs + [None]
    else:
        labels = [f"≤ {fmt(q)}" for q in qs] + [f"> {fmt(qs[-1])}" if qs else "Toutes"]
        maxs = qs + [None]
        colors = colors[:len(labels)]
    return [{"color": c, "label": l, "max": m} for c, l, m in zip(colors, labels, maxs)]


def _legend_html(classes: list[dict], title: str) -> str:
    items = "".join(
        f'<div class="legend-row"><span class="swatch" style="background:{c["color"]}"></span>'
        f'<span>{html.escape(c["label"])}</span></div>'
        for c in classes
    )
    return (f'<div class="legend-title">{html.escape(title)}</div>{items}'
            '<div class="legend-row"><span class="swatch" style="background:#334155"></span>'
            '<span>Données insuffisantes</span></div>')


def _json_script(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, default=str).replace("</", "<\\/")


def build_choropleth_html(geojson: dict, stats: list[dict], metric: str,
                          national_median: float, national_count: int,
                          filters_label: str, faible_effectif: int = 30) -> str:
    """HTML complet : carte choroplèthe Leaflet des 12 régions dans une iframe."""
    stats_by_name = {r["region_geo"]: r for r in stats}
    values = []
    for r in stats:
        v = r.get(metric)
        if v is not None and not (isinstance(v, float) and np.isnan(v)) and r.get("nb_annonces", 0) > 0:
            values.append(v)
    classes = _classes(values, metric)
    metric_label = {
        "prix_median": "Prix médian (MAD)",
        "ecart_national_pct": "Écart au prix médian national (%)",
        "nb_annonces": "Nombre d'annonces",
    }.get(metric, metric)
    legend_title = {
        "prix_median": "Prix médian (MAD)",
        "ecart_national_pct": "Écart au national",
        "nb_annonces": "Annonces",
    }.get(metric, metric)

    template = r"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1.0"/>
<style>
__LEAFLET_CSS__
html,body{margin:0;padding:0;width:100%;height:100%;background:#0b0e14;color:#f1f5f9;font-family:Manrope,system-ui,sans-serif;overflow:hidden}
#map{position:absolute;inset:0;background:#0b0e14}
.leaflet-container{background:#0b0e14;font-family:Manrope,system-ui,sans-serif}
.leaflet-control-zoom a{background:#121722!important;color:#f1f5f9!important;border-color:rgba(255,255,255,.14)!important}
.leaflet-control-zoom a:hover{background:#18202f!important;color:#f59e0b!important}
.leaflet-control-attribution{background:rgba(8,10,15,.75)!important;color:#94a3b8!important;font-size:9px!important}
.leaflet-control-attribution a{color:#94a3b8!important}
.map-topbar{position:absolute;top:12px;left:12px;z-index:800;max-width:min(340px,calc(100% - 24px));padding:10px 14px;border-radius:12px;background:rgba(8,10,15,.86);border:1px solid rgba(245,158,11,.35);backdrop-filter:blur(10px);box-shadow:0 10px 28px rgba(0,0,0,.45)}
.map-topbar .eyebrow{display:block;font-size:9px;text-transform:uppercase;letter-spacing:.12em;color:#06b6d4;font-weight:700}
.map-topbar strong{display:block;font-size:14px;margin-top:2px}
.map-topbar span.sub{display:block;font-size:11px;color:#94a3b8;margin-top:2px;line-height:1.35}
#legend{position:absolute;bottom:16px;left:12px;z-index:800;background:rgba(8,10,15,.88);border:1px solid rgba(255,255,255,.12);border-radius:12px;padding:10px 12px;font-size:10.5px;color:#cbd5e1;backdrop-filter:blur(10px);max-width:240px}
.legend-title{font-weight:700;color:#f1f5f9;margin-bottom:6px;font-size:11px}
.legend-row{display:flex;align-items:center;gap:8px;margin-top:4px}
.swatch{width:12px;height:12px;border-radius:3px;display:inline-block;flex:0 0 auto;border:1px solid rgba(255,255,255,.15)}
.leaflet-tooltip{background:#0b0e14!important;color:#f1f5f9!important;border:1px solid rgba(245,158,11,.4)!important;border-radius:9px!important;box-shadow:0 8px 22px rgba(0,0,0,.5)!important;font-family:Manrope,sans-serif!important;font-size:11.5px!important;padding:7px 10px!important}
.leaflet-tooltip-top:before{border-top-color:rgba(245,158,11,.4)!important}
.tt-title{font-weight:800;font-size:12px;margin-bottom:3px}
.tt-row{color:#cbd5e1;line-height:1.45}
.tt-row b{color:#f59e0b}
.tt-warn{color:#fbbf24;font-size:10px;margin-top:3px}
.load-error{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;color:#94a3b8;padding:20px;text-align:center}
@media(max-width:640px){#legend{max-width:170px;font-size:9.5px;bottom:10px;left:8px;padding:8px 9px}.map-topbar{padding:8px 10px;top:8px;left:8px}}
</style></head>
<body>
<div id="map"></div>
<div class="map-topbar">
  <span class="eyebrow">Carte choroplèthe · 12 régions du Maroc</span>
  <strong>__METRIC_LABEL__</strong>
  <span class="sub">__FILTERS__ · Prix médian national : __NAT_MEDIAN__ · __NAT_COUNT__ annonces</span>
</div>
<div id="legend">__LEGEND__</div>
<script>__LEAFLET_JS__</script>
<script>
(function(){
  try {
    var GEO = __GEO__;
    var STATS = __STATS__;
    var METRIC = __METRIC__;
    var CLASSES = __CLASSES__;
    var FAIBLE = __FAIBLE__;
    var htmlEsc = function(s){return String(s==null?'':s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');};
    var fmt = function(v){return (v===null||v===undefined||isNaN(v))?'—':Math.round(v).toLocaleString('fr-FR');};
    var colorFor = function(v){
      if(v===null||v===undefined||isNaN(v)) return '#334155';
      for(var i=0;i<CLASSES.length;i++){ if(CLASSES[i].max===null || v<=CLASSES[i].max) return CLASSES[i].color; }
      return CLASSES.length?CLASSES[CLASSES.length-1].color:'#334155';
    };
    var metricValue = function(s){ if(!s) return null; var v=s[METRIC]; if(v===null||v===undefined||isNaN(v)) return null; if(!s.nb_annonces) return null; return v; };
    var map = L.map('map', {zoomControl:false, scrollWheelZoom:false, attributionControl:true}).setView([31.3,-7.2], 6);
    // V3 (audit K1) : zoom en bas à droite pour ne plus masquer le bandeau et la légende.
    L.control.zoom({position:'bottomright'}).addTo(map);
    L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}', {
      maxZoom: 19, minZoom: 4, attribution: 'Tiles &copy; Esri &mdash; Esri, DeLorme, NAVTEQ'
    }).addTo(map);
    L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Reference/MapServer/tile/{z}/{y}/{x}', {
      maxZoom: 19, minZoom: 4, attribution: ''
    }).addTo(map);

    function styleFeature(feature){
      var name = feature.properties.nom_region;
      var s = STATS[name];
      var v = metricValue(s);
      return {
        fillColor: colorFor(v), fillOpacity: v===null?0.35:0.78,
        color: 'rgba(241,245,249,0.55)', weight: 1.1, opacity: 0.9
      };
    }
    function tooltipHtml(name){
      var s = STATS[name];
      if(!s || !s.nb_annonces) return '<div class="tt-title">'+htmlEsc(name)+'</div><div class="tt-row">Aucune annonce pour ces critères</div>';
      var med = fmt(s.prix_median)+' MAD';
      var gap = (s.ecart_national_pct===null||isNaN(s.ecart_national_pct))?'—':((s.ecart_national_pct>0?'+':'')+Number(s.ecart_national_pct).toFixed(1)+' %');
      var h = '<div class="tt-title">'+htmlEsc(name)+'</div>';
      h += '<div class="tt-row">Prix médian : <b>'+med+'</b></div>';
      h += '<div class="tt-row">Écart national : <b>'+gap+'</b></div>';
      h += '<div class="tt-row">Annonces : <b>'+Number(s.nb_annonces).toLocaleString('fr-FR')+'</b></div>';
      if(s.nb_annonces < FAIBLE) h += '<div class="tt-warn">⚠ Effectif faible (< '+FAIBLE+' annonces) : lecture prudente</div>';
      return h;
    }
    var layer = L.geoJSON(GEO, {
      style: styleFeature,
      onEachFeature: function(feature, lyr){
        var name = feature.properties.nom_region;
        lyr.bindTooltip(tooltipHtml(name), {sticky:true, direction:'top', opacity:1});
        lyr.on('mouseover', function(){ lyr.setStyle({weight:2.4, color:'#f59e0b', fillOpacity:0.92}); });
        lyr.on('mouseout', function(){ lyr.setStyle(styleFeature(feature)); });
      }
    }).addTo(map);
    map.fitBounds(layer.getBounds().pad(0.04));
  } catch (err) {
    document.getElementById('map').innerHTML = '<div class="load-error">Carte indisponible : '+String(err)+'</div>';
  }
})();
</script>
</body></html>"""
    return (template
            .replace("__LEAFLET_CSS__", _assets()["css"])
            .replace("__LEAFLET_JS__", _assets()["js"])
            .replace("__METRIC_LABEL__", html.escape(metric_label))
            .replace("__FILTERS__", html.escape(filters_label))
            .replace("__NAT_MEDIAN__", f"{national_median:,.0f} MAD" if national_median == national_median else "—")
            .replace("__NAT_COUNT__", f"{national_count:,}".replace(",", " "))
            .replace("__LEGEND__", _legend_html(classes, legend_title))
            .replace("__GEO__", _json_script(geojson))
            .replace("__STATS__", _json_script(stats_by_name))
            .replace("__METRIC__", _json_script(metric))
            .replace("__CLASSES__", _json_script(classes))
            .replace("__FAIBLE__", str(int(faible_effectif))))


def build_store_map_html(points: list[dict], metric: str, national_median: float,
                         filters_label: str, geojson: dict | None = None,
                         faible_effectif: int = 30) -> str:
    """HTML complet : carte Leaflet + markercluster des points de vente (villes).

    Les dicts d'entrée ne sont jamais mutés (copie locale avant ajout de `color`).
    """
    pts = [dict(p) for p in points]
    vals = [p.get(metric) for p in pts if p.get(metric) is not None]
    classes = _classes(vals, metric)
    for p in pts:
        v = p.get(metric)
        p["color"] = "#334155"
        if v is not None:
            for c in classes:
                if c["max"] is None or v <= c["max"]:
                    p["color"] = c["color"]
                    break
    quick = [{"ville": p["ville"], "region": p["region"], "lat": p["latitude"], "lon": p["longitude"],
              "nb": int(p["nb_annonces"]), "median": float(p["prix_median"]),
              "gap": float(p["ecart_national_pct"]), "agregat": bool(p.get("est_agregat")),
              "value": (None if p.get(metric) is None else float(p.get(metric))),
              "color": p["color"]} for p in pts]
    total_ads = int(sum(p["nb"] for p in quick))
    legend_title = {
        "prix_median": "Prix médian (MAD)",
        "ecart_national_pct": "Écart au national",
        "nb_annonces": "Annonces",
    }.get(metric, metric)
    metric_label = {
        "prix_median": "Prix médian par point de vente",
        "ecart_national_pct": "Écart au prix médian national",
        "nb_annonces": "Volume d'annonces par point de vente",
    }.get(metric, metric)

    template = r"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1.0"/>
<style>
__LEAFLET_CSS__
html,body{margin:0;padding:0;width:100%;height:100%;background:#0b0e14;color:#f1f5f9;font-family:Manrope,system-ui,sans-serif;overflow:hidden}
#map{position:absolute;inset:0;background:#0b0e14}
.leaflet-container{background:#0b0e14;font-family:Manrope,system-ui,sans-serif}
.leaflet-control-zoom a{background:#121722!important;color:#f1f5f9!important;border-color:rgba(255,255,255,.14)!important}
.leaflet-control-zoom a:hover{background:#18202f!important;color:#f59e0b!important}
.leaflet-control-attribution{background:rgba(8,10,15,.75)!important;color:#94a3b8!important;font-size:9px!important}
.leaflet-control-attribution a{color:#94a3b8!important}
.map-topbar{position:absolute;top:12px;left:12px;z-index:1000;max-width:min(360px,calc(100% - 24px));padding:10px 14px;border-radius:12px;background:rgba(8,10,15,.88);border:1px solid rgba(6,182,212,.35);backdrop-filter:blur(10px);box-shadow:0 10px 28px rgba(0,0,0,.45);pointer-events:none}
.map-topbar .eyebrow{display:block;font-size:9px;text-transform:uppercase;letter-spacing:.12em;color:#f59e0b;font-weight:700}
.map-topbar strong{display:block;font-size:14px;margin-top:2px}
.map-topbar span.sub{display:block;font-size:11px;color:#94a3b8;margin-top:2px;line-height:1.35}
#legend{position:absolute;bottom:16px;left:12px;z-index:1000;background:rgba(8,10,15,.9);border:1px solid rgba(255,255,255,.12);border-radius:12px;padding:10px 12px;font-size:10.5px;color:#cbd5e1;backdrop-filter:blur(10px);max-width:240px}
.legend-title{font-weight:700;color:#f1f5f9;margin-bottom:6px;font-size:11px}
.legend-row{display:flex;align-items:center;gap:8px;margin-top:4px}
.swatch{width:12px;height:12px;border-radius:3px;display:inline-block;flex:0 0 auto;border:1px solid rgba(255,255,255,.15)}
.cluster-wrap{background:transparent;border:0}
.cluster{display:flex;align-items:center;justify-content:center;border-radius:50%;background:rgba(245,158,11,.92);color:#0b0e14;font-weight:800;font-size:11px;border:2px solid rgba(255,251,235,.85);box-shadow:0 0 0 5px rgba(245,158,11,.22),0 8px 18px rgba(0,0,0,.45);font-family:Manrope,sans-serif}
.pin-wrap{background:transparent;border:0}
.pin{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:0;background:rgba(11,14,20,.92);border:1.5px solid #f59e0b;border-radius:9px;padding:3px 6px;width:70px;box-sizing:border-box;text-align:center;box-shadow:0 6px 16px rgba(0,0,0,.45)}
.pin-price{font-size:10px;font-weight:800;color:#f1f5f9;line-height:1.15;white-space:nowrap}
.pin-count{font-size:8.5px;color:#94a3b8;line-height:1.15;white-space:nowrap}
.leaflet-popup-content-wrapper{background:#0b0e14!important;color:#f1f5f9!important;border:1px solid rgba(245,158,11,.4)!important;border-radius:12px!important;box-shadow:0 14px 30px rgba(0,0,0,.55)!important}
.leaflet-popup-content{margin:12px 14px!important;font-family:Manrope,sans-serif!important;font-size:12px!important;min-width:190px}
.leaflet-popup-tip{background:#0b0e14!important}
.leaflet-container a.leaflet-popup-close-button{color:#94a3b8!important}
.pop-title{font-weight:800;font-size:13.5px;color:#f1f5f9}
.pop-region{font-size:10.5px;color:#06b6d4;margin-bottom:7px}
.pop-grid{display:grid;grid-template-columns:1fr 1fr;gap:6px}
.pop-grid div{background:rgba(255,255,255,.04);border:1px solid rgba(255,255,255,.07);border-radius:8px;padding:5px 7px}
.pop-grid span{display:block;font-size:9px;color:#94a3b8;text-transform:uppercase;letter-spacing:.06em}
.pop-grid strong{display:block;font-size:11.5px;color:#f1f5f9;margin-top:1px}
.pop-note{margin-top:7px;font-size:9.5px;color:#94a3b8;line-height:1.35}
.load-error{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;color:#94a3b8;padding:20px;text-align:center}
@media(max-width:640px){#legend{max-width:170px;font-size:9.5px;bottom:10px;left:8px;padding:8px 9px}.map-topbar{padding:8px 10px;top:8px;left:8px}}
</style></head>
<body>
<div id="map"></div>
<div class="map-topbar">
  <span class="eyebrow">Leaflet · markercluster · points de vente</span>
  <strong>__METRIC_LABEL__</strong>
  <span class="sub">__FILTERS__ · __NB_POINTS__ points · __TOTAL_ADS__ annonces · médiane nationale __NAT_MEDIAN__</span>
</div>
<div id="legend">__LEGEND__</div>
<script>__LEAFLET_JS__</script>
<script>
(function(){
  try {
    var POINTS = __POINTS__;
    var GEO = __GEO__;
    var mask = 0xffffff;
    var htmlEsc = function(s){return String(s==null?'':s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;').replace(/'/g,'&#39;');};
    var fmt = function(v){return (v===null||v===undefined||isNaN(v))?'—':Math.round(v).toLocaleString('fr-FR');};
    var shortPrice = function(v){ return v>=1000000 ? (v/1000000).toFixed(1).replace('.0','')+'M' : Math.round(v/1000)+'k'; };
    var map = L.map('map', {zoomControl:false, scrollWheelZoom:false, attributionControl:true}).setView([31.3,-7.2], 6);
    // V3 (audit K1) : zoom en bas à droite pour ne plus masquer le bandeau et la légende.
    L.control.zoom({position:'bottomright'}).addTo(map);
    L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}', {
      maxZoom: 19, minZoom: 4, attribution: 'Tiles &copy; Esri &mdash; Esri, DeLorme, NAVTEQ'
    }).addTo(map);
    L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Reference/MapServer/tile/{z}/{y}/{x}', {
      maxZoom: 19, minZoom: 4, attribution: ''
    }).addTo(map);

    if (GEO) {
      L.geoJSON(GEO, {interactive:false, style:{fillColor:'#94a3b8', fillOpacity:0.025, color:'rgba(148,163,184,0.22)', weight:0.8, dashArray:'3 4'}}).addTo(map);
    }

    if (!POINTS.length) {
      document.getElementById('map').innerHTML = '<div class="load-error">Aucun point de vente pour ces critères.</div>';
      return;
    }

    var cluster = L.markerClusterGroup({
      showCoverageOnHover: false,
      maxClusterRadius: 58,
      spiderfyOnMaxZoom: true,
      disableClusteringAtZoom: 12,
      iconCreateFunction: function(cl){
        var total = 0;
        cl.getAllChildMarkers().forEach(function(m){ total += (m.options.count || 1); });
        var size = total > 2500 ? 58 : (total > 600 ? 50 : (total > 120 ? 43 : 36));
        return L.divIcon({
          html: '<div class="cluster" style="width:'+size+'px;height:'+size+'px">'+total.toLocaleString('fr-FR')+'</div>',
          className: 'cluster-wrap', iconSize: [size, size], iconAnchor: [size/2, size/2]
        });
      }
    });

    POINTS.forEach(function(p){
      var pin = '<div class="pin" style="border-color:'+p.color+';box-shadow:0 0 14px '+p.color+'55,0 6px 16px rgba(0,0,0,.45)">'
        + '<span class="pin-price">'+shortPrice(p.median)+' MAD</span>'
        + '<span class="pin-count">'+p.nb.toLocaleString('fr-FR')+' ann.</span></div>';
      var icon = L.divIcon({className:'pin-wrap', html:pin, iconSize:[72,36], iconAnchor:[36,18], popupAnchor:[0,-16]});
      var marker = L.marker([p.lat, p.lon], {icon:icon, count:p.nb, riseOnHover:true});
      var note = p.agregat ? '<div class="pop-note">Agrégat des localités sans coordonnées propres (position décalée près du centroïde régional, pas une ville réelle).</div>' : '';
      var gapTxt = (p.gap===null||isNaN(p.gap))?'—':((p.gap>0?'+':'')+Number(p.gap).toFixed(1)+' %');
      var popup = '<div class="pop"><div class="pop-title">'+htmlEsc(p.ville)+'</div>'
        + '<div class="pop-region">'+htmlEsc(p.region)+'</div>'
        + '<div class="pop-grid">'
        + '<div><span>Annonces</span><strong>'+p.nb.toLocaleString('fr-FR')+'</strong></div>'
        + '<div><span>Prix médian</span><strong>'+fmt(p.median)+' MAD</strong></div>'
        + '<div><span>Écart national</span><strong>'+gapTxt+'</strong></div>'
        + '<div><span>Prix moyen</span><strong>'+fmt(p.moyen)+' MAD</strong></div>'
        + '</div>'+note+'</div>';
      marker.bindPopup(popup, {maxWidth: 260});
      cluster.addLayer(marker);
    });
    map.addLayer(cluster);
    var bounds = L.latLngBounds(POINTS.map(function(p){ return [p.lat, p.lon]; }));
    map.fitBounds(bounds.pad(0.12), {maxZoom: 9});
  } catch (err) {
    document.getElementById('map').innerHTML = '<div class="load-error">Carte indisponible : '+String(err)+'</div>';
  }
})();
</script>
</body></html>"""
    # Ajoute le prix moyen aux points (utilisé dans la popup)
    for p in quick:
        src = next((x for x in pts if x["ville"] == p["ville"] and x["region"] == p["region"]), None)
        p["moyen"] = float(src["prix_moyen"]) if src is not None and src.get("prix_moyen") is not None else None
    return (template
            .replace("__LEAFLET_CSS__", _assets()["css"])
            .replace("__LEAFLET_JS__", _assets()["js"])
            .replace("__METRIC_LABEL__", html.escape(metric_label))
            .replace("__FILTERS__", html.escape(filters_label))
            .replace("__NB_POINTS__", f"{len(quick):,}".replace(",", " "))
            .replace("__TOTAL_ADS__", f"{total_ads:,}".replace(",", " "))
            .replace("__NAT_MEDIAN__", f"{national_median:,.0f} MAD" if national_median == national_median else "—")
            .replace("__LEGEND__", _legend_html(classes, legend_title))
            .replace("__POINTS__", _json_script(quick))
            .replace("__GEO__", _json_script(geojson) if geojson else "null"))
