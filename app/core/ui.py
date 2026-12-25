"""Composants HTML et injection du design system (app.css)."""

from __future__ import annotations

import html
import streamlit as st

from .data import APP_DIR, CSS_FILE
from .svg import img, uri


def inject_css() -> None:
    """Charge app.css (design system, typographie Manrope, composants, responsive)."""
    css = CSS_FILE.read_text(encoding="utf-8")
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def _esc(v) -> str:
    return html.escape(str(v))


def fmt_int(v: float) -> str:
    """Entier formaté à la française : espace comme séparateur de milliers."""
    return f"{v:,.0f}".replace(",", " ")


def hero(eyebrow: str, title: str, highlight: str, subtitle: str, kpis: list[dict],
         hero_img: str = "hero", subtitle_html: bool = False) -> None:
    """Bandeau d'accueil. Par défaut tout le texte est échappé ; subtitle_html=True
    autorise explicitement le balisage interne (<strong>, <code>) dans le sous-titre."""
    kpi_html = "".join(
        f'<div class="kpi-item"><span class="kpi-val {k.get("accent", "")}">{_esc(k["value"])}</span>'
        f'<span class="kpi-label">{_esc(k["label"])}</span></div>'
        for k in kpis
    )
    sub_html = subtitle if subtitle_html else _esc(subtitle)
    st.markdown(
        '<section class="fg-hero">'
        '<div class="fg-hero-copy">'
        f'<span class="fg-pill">{img("sparkles", "", "fg-icon-sm")} {_esc(eyebrow)}</span>'
        f'<h1 class="fg-hero-title">{_esc(title)} <span class="fg-hero-highlight">{_esc(highlight)}</span></h1>'
        f'<p class="fg-hero-sub">{sub_html}</p>'
        f'<div class="fg-kpi-grid">{kpi_html}</div>'
        '</div>'
        f'<div class="fg-hero-art"><img src="{uri(hero_img)}" alt="Illustration estimation prix voiture Maroc"/></div>'
        '</section>',
        unsafe_allow_html=True,
    )


def page_header(eyebrow: str, title: str, desc: str = "", icon: str = "car",
                desc_html: bool = False) -> None:
    desc_html_out = (desc if desc_html else _esc(desc)) if desc else ""
    st.markdown(
        '<header class="fg-page-header">'
        f'<div class="fg-page-icon">{img(icon, "", "fg-icon-lg")}</div>'
        '<div>'
        f'<span class="fg-eyebrow">{_esc(eyebrow)}</span>'
        f'<h1 class="fg-page-title">{_esc(title)}</h1>'
        + (f'<p class="fg-page-desc">{desc_html_out}</p>' if desc else "")
        + '</div></header>',
        unsafe_allow_html=True,
    )


def section_header(eyebrow: str, title: str, desc: str = "", icon: str | None = None,
                   desc_html: bool = False) -> None:
    icon_html = f'<div class="fg-section-icon">{img(icon, "", "fg-icon")}</div>' if icon else ""
    desc_html_out = (desc if desc_html else _esc(desc)) if desc else ""
    st.markdown(
        '<div class="fg-section-head">'
        + icon_html +
        '<div>'
        f'<span class="fg-eyebrow">{_esc(eyebrow)}</span>'
        f'<h2 class="fg-section-title">{_esc(title)}</h2>'
        + (f'<p class="fg-section-desc">{desc_html_out}</p>' if desc else "")
        + '</div></div>',
        unsafe_allow_html=True,
    )


def kpi_grid(items: list[dict], cols: int | None = None) -> None:
    cells = "".join(
        f'<div class="fg-metric-card"><span class="fg-metric-icon">{img(i.get("icon", "gauge"), "", "fg-icon")}</span>'
        f'<div><span class="fg-metric-value {i.get("accent", "")}">{_esc(i["value"])}</span>'
        f'<span class="fg-metric-label">{_esc(i["label"])}</span>'
        + (f'<span class="fg-metric-note">{_esc(i["note"])}</span>' if i.get("note") else "")
        + '</div></div>'
        for i in items
    )
    style = f' style="--fg-cols:{cols}"' if cols else ""
    st.markdown(f'<div class="fg-metric-grid"{style}>{cells}</div>', unsafe_allow_html=True)


def feature_cards(cards: list[dict], text_html: bool = False) -> None:
    html_cards = "".join(
        f'<article class="fg-card">'
        f'<div class="fg-card-icon">{img(c.get("icon", "car"), "", "fg-icon")}</div>'
        f'<span class="fg-card-tag">{_esc(c.get("tag", ""))}</span>'
        f'<h3 class="fg-card-title">{_esc(c["title"])}</h3>'
        f'<p class="fg-card-text">{c["text"] if text_html else _esc(c["text"])}</p>'
        + (f'<div class="fg-card-foot">{_esc(c["foot"])}</div>' if c.get("foot") else "")
        + '</article>'
        for c in cards
    )
    st.markdown(f'<div class="fg-card-grid">{html_cards}</div>', unsafe_allow_html=True)


def callout(text: str, kind: str = "info", title: str | None = None,
            text_html: bool = False) -> None:
    icons = {"info": "info", "warn": "shield", "ok": "shield", "tip": "sparkles"}
    title_html = f'<strong class="fg-callout-title">{_esc(title)}</strong>' if title else ""
    body = text if text_html else _esc(text)
    st.markdown(
        f'<div class="fg-callout fg-callout-{kind}">{img(icons.get(kind, "info"), "", "fg-icon")}'
        f'<div>{title_html}<span>{body}</span></div></div>',
        unsafe_allow_html=True,
    )


def result_card(prix_mad: float, interval_lo: float, interval_hi: float, devise: str,
                eur_rate: float, delta_national_pct: float | None, model_name: str,
                via_api: bool = False) -> None:
    if devise.startswith("EUR"):
        value = fmt_int(prix_mad / eur_rate)
        unit = "EUR"
        sub = f"≈ {fmt_int(prix_mad)} MAD · 1 EUR ≈ {eur_rate:.1f} MAD"
    else:
        value = fmt_int(prix_mad)
        unit = "MAD"
        sub = f"≈ {fmt_int(prix_mad / eur_rate)} EUR (taux indicatif)"
    delta_html = ""
    if delta_national_pct is not None:
        cls = "up" if delta_national_pct >= 0 else "down"
        sign = "+" if delta_national_pct >= 0 else ""
        delta_html = (f'<span class="fg-delta fg-delta-{cls}">{sign}{delta_national_pct:.1f} % '
                      f'vs prix médian national</span>')
    st.markdown(
        '<div class="fg-result">'
        '<div class="fg-result-top">'
        f'<span class="fg-result-label">{img("coins", "", "fg-icon")} Estimation du prix affiché</span>'
        f'<span class="fg-tag">{_esc(model_name)}{" · via API" if via_api else " · modèle local"}</span>'
        '</div>'
        f'<div class="fg-result-value"><span class="fg-result-number">{value}</span>'
        f'<span class="fg-result-unit">{unit}</span></div>'
        f'<div class="fg-result-sub">{_esc(sub)}</div>'
        f'<div class="fg-result-range">{img("target", "", "fg-icon-sm")} Intervalle de prédiction 80 % : '
        f'<strong>{fmt_int(interval_lo)} – {fmt_int(interval_hi)} MAD</strong></div>'
        f'{delta_html}'
        '</div>',
        unsafe_allow_html=True,
    )


def footer() -> None:
    from .figures import figures
    F = figures()
    nb = f"{F['n_lignes_brutes']:,}".replace(",", " ")
    na = f"{F['n_annonces']:,}".replace(",", " ")
    st.markdown(
        '<footer class="fg-footer">'
        f'{img("logo", "", "fg-icon-sm")}'
        '<div><strong>Plateforme d\'estimation des prix des voitures d\'occasion — Maroc</strong>'
        f'<span>Capstone Data Science / SIG · EHTP · Pr. Abdelhamid Fadil · Données Avito réelles '
        f'({nb} lignes collectées, {na} annonces structurées) · '
        'Prix affiché ≠ prix de transaction.</span></div>'
        '</footer>',
        unsafe_allow_html=True,
    )


def sidebar_brand() -> None:
    st.markdown(
        '<div class="fg-brand">'
        f'<img src="{uri("logo")}" alt="Logo" class="fg-brand-logo"/>'
        '<div><span class="fg-brand-title">AutoValue <em>MA</em></span>'
        '<span class="fg-brand-sub">Estimation · Data Science &amp; SIG</span></div>'
        '</div>',
        unsafe_allow_html=True,
    )


def sidebar_footer(meta: dict | None = None) -> None:
    from .figures import figures
    F = figures()
    model = (meta or {}).get("model_name", F["model_name"])
    na = f"{F['n_annonces']:,}".replace(",", " ")
    st.markdown(
        '<div class="fg-side-foot">'
        f'{img("shield", "", "fg-icon-sm")}'
        f'<div><span>Modèle {_esc(model)}</span>'
        f'<span>{na} annonces · {F["regions"]} régions</span></div>'
        '</div>',
        unsafe_allow_html=True,
    )
