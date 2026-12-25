"""Illustrations et icônes SVG personnalisées, embarquées comme images data:image/svg+xml."""

from __future__ import annotations

import base64

_AMBER = "#f59e0b"
_CYAN = "#06b6d4"
_SLATE = "#94a3b8"
_WHITE = "#f1f5f9"
_EMERALD = "#10b981"
_ROSE = "#f43f5e"


def _wrap(body: str, viewbox: str = "0 0 24 24") -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{viewbox}" fill="none" '
        f'stroke-linecap="round" stroke-linejoin="round">{body}</svg>'
    )


def data_uri(svg: str) -> str:
    """Encode un SVG en data URI base64 (utilisable dans <img src=...>)."""
    encoded = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return f"data:image/svg+xml;base64,{encoded}"


# --- Icônes 24x24 dessinées pour le projet ---
_ICONS = {
    "logo": _wrap(
        f'<rect x="2" y="2" width="20" height="20" rx="6" fill="#121722" stroke="{_AMBER}" stroke-width="1.4"/>'
        f'<path d="M5.5 14.2h13M6.2 11.2l1.5-3.1c.2-.5.7-.8 1.2-.8h5.6c.5 0 1 .3 1.2.8l1.6 3.1" stroke="{_WHITE}" stroke-width="1.25"/>'
        f'<circle cx="8.3" cy="14.2" r="1.5" fill="{_AMBER}"/>'
        f'<circle cx="15.7" cy="14.2" r="1.5" fill="{_AMBER}"/>'
        f'<path d="M12 4.2c1.1 0 2 .9 2 2 0 1.5-2 3.6-2 3.6s-2-2.1-2-3.6c0-1.1.9-2 2-2z" fill="{_CYAN}"/>'
        f'<circle cx="12" cy="6.1" r="0.65" fill="#0b0e14"/>'
    ),
    "car": _wrap(
        f'<path d="M3.5 15.5v-2.1l1.9-4.2c.3-.6.9-1 1.6-1h8.9c.7 0 1.3.4 1.6 1l2.1 4.2v2.1" stroke="{_AMBER}" stroke-width="1.6"/>'
        f'<path d="M5.4 9.4h13.2M3.5 13h17" stroke="{_SLATE}" stroke-width="1.3"/>'
        f'<circle cx="7.6" cy="15.6" r="1.8" fill="#0b0e14" stroke="{_WHITE}" stroke-width="1.4"/>'
        f'<circle cx="16.4" cy="15.6" r="1.8" fill="#0b0e14" stroke="{_WHITE}" stroke-width="1.4"/>'
    ),
    "map": _wrap(
        f'<path d="M3 6.5l5.5-2 7 2 5.5-2v13l-5.5 2-7-2-5.5 2z" stroke="{_CYAN}" stroke-width="1.5"/>'
        f'<path d="M8.5 4.5v13M15.5 6.5v13" stroke="{_SLATE}" stroke-width="1.2"/>'
        f'<path d="M12 8.1c1.3 0 2.4 1 2.4 2.4 0 1.8-2.4 4.3-2.4 4.3s-2.4-2.5-2.4-4.3c0-1.4 1.1-2.4 2.4-2.4z" fill="{_AMBER}" stroke="{_AMBER}" stroke-width="0.8"/>'
        f'<circle cx="12" cy="10.5" r="0.75" fill="#0b0e14"/>'
    ),
    "chart": _wrap(
        f'<path d="M4 19.5h16" stroke="{_SLATE}" stroke-width="1.4"/>'
        f'<rect x="6" y="12" width="2.6" height="5.5" rx="0.7" fill="{_SLATE}"/>'
        f'<rect x="10.7" y="8.5" width="2.6" height="9" rx="0.7" fill="{_CYAN}"/>'
        f'<rect x="15.4" y="5" width="2.6" height="12.5" rx="0.7" fill="{_AMBER}"/>'
        f'<path d="M5.5 9.8l4-3 3.4 1.4 5-3.1" stroke="{_EMERALD}" stroke-width="1.4"/>'
        f'<path d="M15.6 5.1h2.5v2.4" stroke="{_EMERALD}" stroke-width="1.4"/>'
    ),
    "database": _wrap(
        f'<ellipse cx="12" cy="5.8" rx="7" ry="2.8" stroke="{_CYAN}" stroke-width="1.5"/>'
        f'<path d="M5 5.8v6.2c0 1.5 3.1 2.8 7 2.8s7-1.3 7-2.8V5.8" stroke="{_CYAN}" stroke-width="1.5"/>'
        f'<path d="M5 12v6.2c0 1.5 3.1 2.8 7 2.8s7-1.3 7-2.8V12" stroke="{_SLATE}" stroke-width="1.5"/>'
        f'<path d="M9.3 8.9h5.4M9.3 15.1h5.4" stroke="{_AMBER}" stroke-width="1.2"/>'
    ),
    "shield": _wrap(
        f'<path d="M12 3l7 2.7v5.6c0 4.3-2.9 7.8-7 9.7-4.1-1.9-7-5.4-7-9.7V5.7z" stroke="{_EMERALD}" stroke-width="1.5"/>'
        f'<path d="M8.6 12.2l2.3 2.3 4.5-4.8" stroke="{_EMERALD}" stroke-width="1.7"/>'
    ),
    "gauge": _wrap(
        f'<path d="M4.2 16.5a8.5 8.5 0 1115.6 0" stroke="{_SLATE}" stroke-width="1.5"/>'
        f'<path d="M12 14.5l4.2-4.6" stroke="{_AMBER}" stroke-width="1.9"/>'
        f'<circle cx="12" cy="14.8" r="1.5" fill="{_CYAN}"/>'
        f'<path d="M5.8 12.2l1.5.8M18.2 12.2l-1.5.8M12 5.5v1.7" stroke="{_SLATE}" stroke-width="1.2"/>'
    ),
    "route": _wrap(
        f'<path d="M5 19c3-1 3-6 7-6s4-5 7-6" stroke="{_CYAN}" stroke-width="1.6" stroke-dasharray="2.2 2"/>'
        f'<circle cx="5" cy="19" r="2" fill="{_AMBER}"/>'
        f'<circle cx="12" cy="13" r="1.6" fill="{_WHITE}"/>'
        f'<path d="M17.2 4.2c1.1 0 2 .9 2 2 0 1.5-2 3.4-2 3.4s-2-1.9-2-3.4c0-1.1.9-2 2-2z" fill="{_ROSE}"/>'
    ),
    "sparkles": _wrap(
        f'<path d="M12 3.5l1.5 4.4 4.4 1.5-4.4 1.5L12 15.3l-1.5-4.4L6.1 9.4l4.4-1.5z" fill="{_AMBER}"/>'
        f'<path d="M18.5 14l.8 2.2 2.2.8-2.2.8-.8 2.2-.8-2.2-2.2-.8 2.2-.8z" fill="{_CYAN}"/>'
        f'<path d="M5.2 15.2l.6 1.6 1.6.6-1.6.6-.6 1.6-.6-1.6-1.6-.6 1.6-.6z" fill="{_SLATE}"/>'
    ),
    "store": _wrap(
        f'<path d="M4 9.5l1.5-4.5h13L20 9.5" stroke="{_AMBER}" stroke-width="1.5"/>'
        f'<path d="M4 9.5c0 1.3 1 2.3 2.3 2.3s2.2-1 2.2-2.3c0 1.3 1 2.3 2.3 2.3s2.2-1 2.2-2.3c0 1.3 1 2.3 2.3 2.3S19.9 10.8 20 9.5" stroke="{_AMBER}" stroke-width="1.4"/>'
        f'<path d="M5.5 12.3v7.2h13v-7.2M10 19.5v-4.2h4v4.2" stroke="{_SLATE}" stroke-width="1.5"/>'
    ),
    "cpu": _wrap(
        f'<rect x="7" y="7" width="10" height="10" rx="2" stroke="{_CYAN}" stroke-width="1.5"/>'
        f'<rect x="10" y="10" width="4" height="4" rx="1" fill="{_AMBER}"/>'
        f'<path d="M9.5 3.5V7M14.5 3.5V7M9.5 17v3.5M14.5 17v3.5M3.5 9.5H7M3.5 14.5H7M17 9.5h3.5M17 14.5h3.5" stroke="{_SLATE}" stroke-width="1.4"/>'
    ),
    "info": _wrap(
        f'<circle cx="12" cy="12" r="8.8" stroke="{_CYAN}" stroke-width="1.5"/>'
        f'<path d="M12 10.7v5.4" stroke="{_WHITE}" stroke-width="1.7"/>'
        f'<circle cx="12" cy="7.9" r="1" fill="{_AMBER}"/>'
    ),
    "target": _wrap(
        f'<circle cx="12" cy="12" r="8" stroke="{_SLATE}" stroke-width="1.4"/>'
        f'<circle cx="12" cy="12" r="4.4" stroke="{_CYAN}" stroke-width="1.4"/>'
        f'<circle cx="12" cy="12" r="1.5" fill="{_AMBER}"/>'
        f'<path d="M12 2.5v3M12 18.5v3M2.5 12h3M18.5 12h3" stroke="{_SLATE}" stroke-width="1.3"/>'
    ),
    "coins": _wrap(
        f'<ellipse cx="12" cy="6.5" rx="6.5" ry="2.6" stroke="{_AMBER}" stroke-width="1.4"/>'
        f'<path d="M5.5 6.5v4.5c0 1.4 2.9 2.6 6.5 2.6s6.5-1.2 6.5-2.6V6.5" stroke="{_AMBER}" stroke-width="1.4"/>'
        f'<path d="M5.5 11v4.5c0 1.4 2.9 2.6 6.5 2.6s6.5-1.2 6.5-2.6V11" stroke="{_SLATE}" stroke-width="1.4"/>'
    ),
    "table_chart": _wrap(
        f'<rect x="3.5" y="4.5" width="17" height="15" rx="2.4" stroke="{_SLATE}" stroke-width="1.5"/>'
        f'<path d="M3.5 9.5h17" stroke="{_SLATE}" stroke-width="1.4"/>'
        f'<path d="M3.5 14.5h17M9.5 9.5v10M15 9.5v10" stroke="{_SLATE}" stroke-width="1.1"/>'
        f'<rect x="5.6" y="6.2" width="3" height="1.6" rx="0.5" fill="{_AMBER}"/>'
        f'<rect x="11.2" y="11.2" width="2.6" height="2.1" rx="0.5" fill="{_CYAN}"/>'
        f'<rect x="6" y="16.2" width="2.4" height="2" rx="0.5" fill="{_AMBER}"/>'
    ),
    "school": _wrap(
        f'<path d="M2.8 9.2L12 4.5l9.2 4.7L12 13.9z" fill="rgba(245,158,11,0.18)" stroke="{_AMBER}" stroke-width="1.5"/>'
        f'<path d="M6.3 11.4v4.3c0 1.5 2.6 2.7 5.7 2.7s5.7-1.2 5.7-2.7v-4.3" stroke="{_CYAN}" stroke-width="1.5"/>'
        f'<path d="M21.2 9.2v5.2" stroke="{_AMBER}" stroke-width="1.5"/>'
        f'<circle cx="21.2" cy="15.1" r="1.2" fill="{_AMBER}"/>'
        f'<path d="M12 8.2v3.4" stroke="{_WHITE}" stroke-width="1.3"/>'
    ),
    "arrow": _wrap(
        f'<path d="M4.5 12h14M13 6.5l5.5 5.5-5.5 5.5" stroke="{_AMBER}" stroke-width="1.8"/>'
    ),
}

# --- Illustration héro (voiture, route, pin géographique, télémétrie) ---
_HERO = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 400" fill="none">'
    '<defs>'
    '<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">'
    '<stop offset="0%" stop-color="#121722"/><stop offset="100%" stop-color="#0b0e14"/></linearGradient>'
    '<linearGradient id="carBody" x1="0" y1="0" x2="1" y2="1">'
    '<stop offset="0%" stop-color="#f59e0b"/><stop offset="100%" stop-color="#b45309"/></linearGradient>'
    '<linearGradient id="road" x1="0" y1="0" x2="1" y2="0">'
    '<stop offset="0%" stop-color="#06b6d4" stop-opacity="0"/><stop offset="50%" stop-color="#06b6d4" stop-opacity="0.7"/><stop offset="100%" stop-color="#f59e0b" stop-opacity="0"/></linearGradient>'
    '</defs>'
    '<rect x="1" y="1" width="558" height="398" rx="26" fill="url(#bg)" stroke="rgba(255,255,255,0.08)"/>'
    # grille télémétrie
    + "".join(f'<path d="M{x} 40V360" stroke="rgba(255,255,255,0.035)" stroke-width="1"/>' for x in range(60, 560, 50))
    + "".join(f'<path d="M40 {y}H520" stroke="rgba(255,255,255,0.035)" stroke-width="1"/>' for y in range(60, 380, 50))
    # polygone carte stylisé
    + f'<path d="M330 70l72 24 54-16 38 34-20 42 26 44-42 38-58 14-46-22-64 10-22-42 30-38-18-46z" fill="rgba(6,182,212,0.08)" stroke="{_CYAN}" stroke-width="1.6" stroke-dasharray="5 5"/>'
    + f'<path d="M350 120l58 16 28 38-34 40-52 6-30-34 12-42z" fill="rgba(245,158,11,0.22)" stroke="{_AMBER}" stroke-width="1.4"/>'
    # pins carte
    + f'<path d="M422 92c9 0 16 7 16 16 0 12-16 28-16 28s-16-16-16-28c0-9 7-16 16-16z" fill="{_ROSE}" stroke="#fda4af" stroke-width="1.4"/>'
    + '<circle cx="422" cy="108" r="5" fill="#0b0e14"/>'
    + f'<path d="M372 176c7 0 12 5 12 12 0 9-12 21-12 21s-12-12-12-21c0-7 5-12 12-12z" fill="{_CYAN}" stroke="#67e8f9" stroke-width="1.2"/>'
    + '<circle cx="372" cy="188" r="3.6" fill="#0b0e14"/>'
    # route
    + '<path d="M28 318c90-36 130-28 196-4 76 28 190 14 308-60" stroke="url(#road)" stroke-width="3" stroke-dasharray="14 10"/>'
    # voiture
    + '<g transform="translate(84 236)">'
    + f'<path d="M12 66h232l-14-36c-4-10-12-16-24-16h-96c-12 0-22 6-30 16l-18 22-38 6c-8 2-12 6-12 14v8c0 4 3 7 7 7h5" fill="url(#carBody)" stroke="#fbbf24" stroke-width="2"/>'
    + '<path d="M98 22h88c8 0 14 3 18 10l12 22H76l14-22c2-6 6-10 8-10z" fill="#0b0e14" stroke="#fbbf24" stroke-width="1.6"/>'
    + '<path d="M126 24v30M166 24v30" stroke="#94a3b8" stroke-width="1.4"/>'
    + '<path d="M30 52h44" stroke="#fde68a" stroke-width="3"/>'
    + '<circle cx="72" cy="70" r="18" fill="#0b0e14" stroke="#f1f5f9" stroke-width="4"/>'
    + '<circle cx="72" cy="70" r="6" fill="#f59e0b"/>'
    + '<circle cx="196" cy="70" r="18" fill="#0b0e14" stroke="#f1f5f9" stroke-width="4"/>'
    + '<circle cx="196" cy="70" r="6" fill="#f59e0b"/>'
    + '</g>'
    # panneau prix
    + '<g transform="translate(330 226)">'
    + '<rect x="0" y="0" width="186" height="92" rx="14" fill="rgba(18,23,34,0.92)" stroke="rgba(245,158,11,0.45)" stroke-width="1.5"/>'
    + '<text x="16" y="28" font-family="Manrope, sans-serif" font-size="11" fill="#94a3b8">Prix médian estimé</text>'
    + '<text x="16" y="62" font-family="Manrope, sans-serif" font-weight="800" font-size="27" fill="#f1f5f9">149 000</text>'
    + '<text x="150" y="62" font-family="Manrope, sans-serif" font-size="11" fill="#f59e0b">MAD</text>'
    + '<path d="M16 76h58l10-8 12 12 10-8 14 4h50" stroke="#06b6d4" stroke-width="2"/>'
    + '</g>'
    + '</svg>'
)


def get_svg(name: str) -> str:
    if name == "hero":
        return _HERO
    if name not in _ICONS:
        raise KeyError(f"Icône SVG inconnue : {name}")
    return _ICONS[name]


def uri(name: str) -> str:
    return data_uri(get_svg(name))


def img(name: str, alt: str = "", cls: str = "fg-icon", width: int | None = None) -> str:
    size = f' width="{width}" height="{width}"' if width else ""
    return f'<img src="{uri(name)}" alt="{alt}" class="{cls}"{size}/>'


ICON_NAMES = sorted(list(_ICONS.keys()) + ["hero"])
