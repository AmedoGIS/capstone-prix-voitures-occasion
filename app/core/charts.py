"""Graphiques Plotly de l'application V3 (thème sombre, police Manrope)."""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

AMBER = "#f59e0b"
CYAN = "#06b6d4"
EMERALD = "#10b981"
ROSE = "#f43f5e"
SLATE = "#94a3b8"
TEXT = "#e2e8f0"
GRID = "rgba(255,255,255,0.06)"
FONT = "Manrope, ui-sans-serif, system-ui, sans-serif"


def _fr(v, fmt: str = ",.0f") -> str:
    """Nombre formaté à la française (espace pour les milliers)."""
    return format(v, fmt).replace(",", " ")


def _layout(fig: go.Figure, height: int = 340, *, legend: bool = True,
            margin: dict | None = None, xaxis: dict | None = None, yaxis: dict | None = None):
    m = dict(margin or {"l": 56, "r": 24, "t": 44, "b": 70})
    if legend and m.get("t", 44) < 72:  # audit K1 : titre et légende ne se superposent pas
        m["t"] = 72
    xa = dict(gridcolor=GRID, zerolinecolor=GRID, linecolor="rgba(255,255,255,0.12)",
              tickfont=dict(size=11, color=SLATE), title_font=dict(size=11, color=SLATE),
              automargin=True)
    xa.update(xaxis or {})
    ya = dict(gridcolor=GRID, zerolinecolor=GRID, linecolor="rgba(255,255,255,0.12)",
              tickfont=dict(size=11, color=SLATE), title_font=dict(size=11, color=SLATE),
              automargin=True)
    ya.update(yaxis or {})
    fig.update_layout(
        height=height,
        margin=m,
        separators=", ",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=FONT, size=12, color=TEXT),
        hoverlabel=dict(bgcolor="#18202f", bordercolor="rgba(255,255,255,0.16)",
                        font=dict(family=FONT, size=12, color=TEXT)),
        showlegend=legend,
        legend=dict(orientation="h", yanchor="bottom", y=1.01, xanchor="left", x=0,
                    font=dict(size=11, color=SLATE), bgcolor="rgba(0,0,0,0)"),
        title=dict(y=0.98, yanchor="top", x=0, xanchor="left") if fig.layout.title.text else None,
        xaxis=xa,
        yaxis=ya,
    )
    return fig


def price_history_chart(df: pd.DataFrame, reference_year: int = 2026, *, marque: str | None = None,
                        modele: str | None = None, selected_year: int | None = None,
                        estimated_price: float | None = None,
                        prix_mad: float | None = None) -> go.Figure:
    """Historique des prix par millésime (données réelles, pas de série temporelle inventée).

    - Ligne nationale : prix médian par année de 1re mise en circulation.
    - Ligne sélection (marque / modèle) : médiane + bande interquartile Q25–Q75.
    - Marqueur : année et prix estimé du véhicule saisi.
    """
    fig = go.Figure()
    d = df.dropna(subset=["annee", "prix_mad"]).copy()
    d["annee"] = d["annee"].astype(int)
    d = d[(d["annee"] >= 2000) & (d["annee"] <= reference_year)]

    nat = d.groupby("annee")["prix_mad"].agg(["median", "count"]).reset_index()
    nat = nat[nat["count"] >= 20]
    if len(nat):
        fig.add_trace(go.Scatter(
            x=nat["annee"], y=nat["median"], name="Marché national (médiane)", mode="lines",
            line=dict(color=SLATE, width=2, dash="dash"),
            hovertemplate="%{x} · médiane %{y:,.0f} MAD<extra>National</extra>"))

    sel = d
    label = "Sélection"
    min_count = 5
    if marque and marque not in ("Toutes", ""):
        sel = sel[sel["marque"] == marque]
        label = marque
        min_count = 4
    if modele and modele not in ("Tous", "Tous les modèles", "Inconnu", ""):
        sel = sel[sel["modele_norm"] == modele]
        label = f"{marque} {modele}"
        min_count = 2

    if len(sel):
        grp = sel.groupby("annee")["prix_mad"].agg(
            median="median", q25=lambda s: s.quantile(0.25), q75=lambda s: s.quantile(0.75),
            count="count").reset_index().sort_values("annee")
        grp = grp[grp["count"] >= min_count]
        if len(grp):
            fig.add_trace(go.Scatter(
                x=pd.concat([grp["annee"], grp["annee"][::-1]]),
                y=pd.concat([grp["q75"], grp["q25"][::-1]]),
                fill="toself", fillcolor="rgba(245,158,11,0.13)", line=dict(width=0),
                hoverinfo="skip", showlegend=False, name=f"{label} Q25–Q75"))
            fig.add_trace(go.Scatter(
                x=grp["annee"], y=grp["median"], name=f"{label} (médiane)", mode="lines+markers",
                line=dict(color=AMBER, width=2.6), marker=dict(size=6, color=AMBER),
                customdata=grp["count"],
                hovertemplate="%{x} · %{y:,.0f} MAD · %{customdata} annonces<extra>" + label + "</extra>"))

    pt_price = estimated_price if estimated_price is not None else prix_mad
    if selected_year is not None and pt_price is not None:
        fig.add_trace(go.Scatter(
            x=[selected_year], y=[pt_price], name="Estimation du véhicule", mode="markers",
            marker=dict(symbol="diamond", size=14, color=CYAN, line=dict(color="#cffafe", width=2)),
            hovertemplate="%{x} · estimation %{y:,.0f} MAD<extra>Véhicule saisi</extra>"))

    fig.update_layout(
        title=dict(text="Trajectoire des prix par millésime (année de mise en circulation)",
                   font=dict(size=13, color=TEXT), x=0, xanchor="left"),
    )
    _layout(fig, height=360, xaxis=dict(title="Année du véhicule"),
            yaxis=dict(title="Prix (MAD)", tickformat=",.0f"))
    return fig


def year_trend_chart(df: pd.DataFrame, reference_year: int = 2026) -> go.Figure:
    d = df.dropna(subset=["annee", "prix_mad"]).copy()
    d["annee"] = d["annee"].astype(int)
    d = d[(d["annee"] >= 2005) & (d["annee"] <= reference_year)]
    g = d.groupby("annee")["prix_mad"].agg(median="median", count="count").reset_index()
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(go.Bar(x=g["annee"], y=g["count"], name="Annonces", marker_color="rgba(6,182,212,0.35)",
                         hovertemplate="%{x} · %{y} annonces<extra>Volume</extra>"), secondary_y=True)
    fig.add_trace(go.Scatter(x=g["annee"], y=g["median"], name="Prix médian", mode="lines+markers",
                             line=dict(color=AMBER, width=2.8), marker=dict(size=5),
                             hovertemplate="%{x} · %{y:,.0f} MAD<extra>Médiane</extra>"), secondary_y=False)
    fig.update_yaxes(title_text="Prix médian (MAD)", secondary_y=False, gridcolor=GRID,
                     tickfont=dict(color=SLATE, size=11), title_font=dict(color=SLATE, size=11),
                     automargin=True)
    fig.update_yaxes(title_text="Annonces", secondary_y=True, showgrid=False,
                     tickfont=dict(color=SLATE, size=11), title_font=dict(color=SLATE, size=11),
                     automargin=True)
    fig.update_xaxes(gridcolor=GRID, tickfont=dict(color=SLATE, size=11), automargin=True)
    fig.update_layout(title=dict(text="Marché national : prix médian et volume par millésime",
                                 font=dict(size=13, color=TEXT), x=0, xanchor="left"))
    _layout(fig, height=350, yaxis=dict(tickformat=",.0f"))
    return fig


def region_bars(stats: pd.DataFrame, metric: str = "prix_median") -> go.Figure:
    d = stats.dropna(subset=[metric] if metric != "nb_annonces" else None).copy()
    d = d[d["nb_annonces"] > 0].sort_values(metric, ascending=True)
    if metric == "prix_median":
        colors, title, fmt = AMBER, "Prix médian par région (MAD)", ",.0f"
    elif metric == "ecart_national_pct":
        colors = [ROSE if v > 0 else CYAN for v in d[metric]]
        title, fmt = "Écart au prix médian national (%)", "+.1f"
    else:
        colors, title, fmt = CYAN, "Nombre d'annonces par région", ",d"
        d[metric] = d[metric].astype(int)
    fig = go.Figure(go.Bar(
        x=d[metric], y=d["region_geo"], orientation="h",
        marker_color=colors if isinstance(colors, list) else colors,
        text=[_fr(v, fmt) for v in d[metric]], textposition="outside", cliponaxis=False,
        textfont=dict(size=10, color=SLATE),
        hovertemplate="%{y} · %{x:,.1f}<extra></extra>"))
    fig.update_layout(title=dict(text=title, font=dict(size=13, color=TEXT), x=0, xanchor="left"))
    _layout(fig, height=430, margin={"l": 170, "r": 74, "t": 44, "b": 44}, legend=False,
            xaxis=dict(title="", tickfont=dict(size=10, color=SLATE)))
    return fig


def top_brands_chart(df: pd.DataFrame, top_n: int = 12) -> go.Figure:
    d = df.dropna(subset=["marque", "prix_mad"]).copy()
    g = d.groupby("marque")["prix_mad"].agg(median="median", count="count").reset_index()
    g = g[g["count"] >= 80].sort_values("median", ascending=True).tail(top_n)
    fig = go.Figure(go.Bar(
        x=g["median"], y=g["marque"], orientation="h", marker_color=AMBER,
        customdata=g["count"],
        text=[_fr(v) for v in g["median"]], textposition="outside", cliponaxis=False,
        textfont=dict(size=10, color=SLATE),
        hovertemplate="%{y} · médiane %{x:,.0f} MAD · %{customdata} annonces<extra></extra>"))
    fig.update_layout(title=dict(text="Prix médian par marque (≥ 80 annonces)",
                                 font=dict(size=13, color=TEXT), x=0, xanchor="left"))
    _layout(fig, height=420, margin={"l": 130, "r": 78, "t": 44, "b": 72}, legend=False,
            xaxis=dict(title="MAD", tickformat=",.0f"))
    return fig


def model_comparison_chart(metrics_df: pd.DataFrame) -> go.Figure:
    d = metrics_df.copy()
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    colors = [SLATE if "Baseline" in m else (CYAN if "Ridge" in m else (EMERALD if "Forest" in m else AMBER))
              for m in d["modele"]]
    fig.add_trace(go.Bar(x=d["modele"], y=d["R2"], name="R² CV", marker_color=colors,
                         text=[f"{v:.3f}".replace(".", ",") for v in d["R2"]], textposition="outside",
                         textfont=dict(size=11, color=TEXT), cliponaxis=False,
                         hovertemplate="%{x} · R² %{y:.3f}<extra></extra>"), secondary_y=False)
    fig.add_trace(go.Scatter(x=d["modele"], y=d["MAE"], name="MAE CV (MAD)", mode="lines+markers",
                             line=dict(color=ROSE, width=2), marker=dict(size=7, symbol="diamond"),
                             hovertemplate="%{x} · MAE %{y:,.0f} MAD<extra></extra>"), secondary_y=True)
    r2_lo = min(-0.05, float(d["R2"].min()) - 0.02)
    r2_hi = max(0.34, float(d["R2"].max()) + 0.03)
    fig.update_yaxes(title_text="R² (CV groupée train)", secondary_y=False, range=[r2_lo, r2_hi],
                     gridcolor=GRID, tickfont=dict(color=SLATE, size=11), automargin=True)
    fig.update_yaxes(title_text="MAE (MAD)", secondary_y=True, showgrid=False,
                     tickformat=",.0f", tickfont=dict(color=SLATE, size=11), automargin=True)
    fig.update_xaxes(tickfont=dict(color=SLATE, size=10), automargin=True)
    fig.update_layout(title=dict(text="Comparaison des candidats — validation croisée groupée 5 plis (train)",
                                 font=dict(size=13, color=TEXT), x=0, xanchor="left"))
    _layout(fig, height=440, margin={"l": 56, "r": 60, "t": 72, "b": 118})
    return fig


def feature_importance_chart(imp_df: pd.DataFrame) -> go.Figure:
    d = imp_df.sort_values("importance", ascending=True)
    fig = go.Figure(go.Bar(
        x=d["importance"], y=d["variable"], orientation="h", marker_color=AMBER,
        text=[f"{v:.3f}".replace(".", ",") for v in d["importance"]], textposition="outside",
        cliponaxis=False, textfont=dict(size=10, color=SLATE),
        hovertemplate="%{y} · baisse du R² %{x:.4f}<extra></extra>"))
    fig.update_layout(title=dict(text="Importance par permutation (hold-out, variables brutes)",
                                 font=dict(size=13, color=TEXT), x=0, xanchor="left"))
    _layout(fig, height=360, margin={"l": 130, "r": 64, "t": 44, "b": 72}, legend=False,
            xaxis=dict(title="Baisse moyenne du R²"))
    return fig


def _sample(pred_df: pd.DataFrame, sample: int = 1500) -> pd.DataFrame:
    if len(pred_df) <= sample:
        return pred_df
    return pred_df.sample(sample, random_state=42)


def pred_vs_actual_chart(pred_df: pd.DataFrame, sample: int = 1500) -> go.Figure:
    d = _sample(pred_df.dropna(subset=["prix_mad", "prediction_mad"]), sample)
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=d["prix_mad"], y=d["prediction_mad"], mode="markers", name="Annonces (échantillon)",
        marker=dict(size=5, color="rgba(245,158,11,0.5)", line=dict(width=0)),
        customdata=d[["marque", "annee", "region"]].fillna("—").to_numpy(),
        hovertemplate="Réel %{x:,.0f} MAD<br>Prédit %{y:,.0f} MAD<br>%{customdata[0]} %{customdata[1]} · %{customdata[2]}<extra></extra>"))
    lo = float(min(d["prix_mad"].min(), d["prediction_mad"].min()))
    hi = float(min(max(d["prix_mad"].quantile(0.99), d["prediction_mad"].quantile(0.99)), 1_200_000))
    fig.add_trace(go.Scatter(x=[lo, hi], y=[lo, hi], mode="lines", name="y = x",
                             line=dict(color=CYAN, dash="dash", width=1.8), hoverinfo="skip"))
    fig.update_layout(title=dict(text=f"Prédiction vs réel — hold-out ({len(pred_df):,} annonces)".replace(",", " "),
                                 font=dict(size=13, color=TEXT), x=0, xanchor="left"))
    _layout(fig, height=400, xaxis=dict(title="Prix réel (MAD)", tickformat=",.0f"),
            yaxis=dict(title="Prix prédit (MAD)", tickformat=",.0f"))
    fig.update_xaxes(range=[0, hi])
    fig.update_yaxes(range=[0, hi])
    return fig


def residuals_chart(pred_df: pd.DataFrame, sample: int = 1500) -> go.Figure:
    d = _sample(pred_df.dropna(subset=["prediction_mad", "residu_mad"]), sample)
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=d["prediction_mad"], y=d["residu_mad"], mode="markers", name="Résidus",
        marker=dict(size=5, color="rgba(6,182,212,0.5)", line=dict(width=0)),
        hovertemplate="Prédit %{x:,.0f} MAD<br>Résidu %{y:,.0f} MAD<extra></extra>"))
    fig.add_trace(go.Scatter(x=[0, float(d["prediction_mad"].max())], y=[0, 0], mode="lines",
                             name="Résidu nul", line=dict(color=ROSE, dash="dash", width=1.8),
                             hoverinfo="skip"))
    fig.update_layout(title=dict(text="Analyse des résidus — réel − prédit (MAD)",
                                 font=dict(size=13, color=TEXT), x=0, xanchor="left"))
    _layout(fig, height=400, xaxis=dict(title="Prix prédit (MAD)", tickformat=",.0f"),
            yaxis=dict(title="Résidu (MAD)", tickformat=",.0f"))
    return fig


def histogram_chart(series: pd.Series, col: str, clip_p99: bool = False) -> go.Figure:
    s = series.dropna()
    if clip_p99 and len(s):
        s = s.clip(upper=s.quantile(0.99))
    fig = go.Figure(go.Histogram(x=s, nbinsx=42, marker_color="rgba(245,158,11,0.65)",
                                 marker_line=dict(color="rgba(245,158,11,0.9)", width=0.6),
                                 hovertemplate="%{x}<br>%{y} annonces<extra></extra>"))
    titles = {
        "prix_mad": "Distribution des prix (MAD, tronquée P99)",
        "annee": "Distribution des années de mise en circulation",
        "kilometrage": "Distribution du kilométrage (km)",
        "age_vehicule": "Distribution de l'âge du véhicule (années)",
        "km_par_an": "Distribution du kilométrage annuel (km/an)",
    }
    axis_labels = {
        "prix_mad": "Prix (MAD)", "annee": "Année du véhicule",
        "kilometrage": "Kilométrage (km)", "age_vehicule": "Âge (années)",
        "km_par_an": "Kilométrage annuel (km/an)",
    }
    fig.update_layout(title=dict(text=titles.get(col, f"Distribution — {col}"),
                                 font=dict(size=13, color=TEXT), x=0, xanchor="left"))
    _layout(fig, height=350, legend=False, xaxis=dict(title=axis_labels.get(col, col), tickformat=",.0f"),
            yaxis=dict(title="Annonces"))
    return fig


def correlation_heatmap(corr: pd.DataFrame) -> go.Figure:
    fig = go.Figure(go.Heatmap(
        z=corr.values, x=list(corr.columns), y=list(corr.index),
        colorscale=[[0, CYAN], [0.5, "#18202f"], [1, AMBER]], zmid=0, zmin=-1, zmax=1,
        text=corr.round(2).values, texttemplate="%{text}", textfont=dict(size=11),
        hovertemplate="%{y} × %{x} · ρ = %{z:.3f}<extra></extra>",
        colorbar=dict(tickfont=dict(color=SLATE, size=10), outlinewidth=0, thickness=12,
                      len=0.92, x=1.015)))
    fig.update_layout(title=dict(text="Corrélation de Spearman (variables numériques)",
                                 font=dict(size=13, color=TEXT), x=0, xanchor="left"))
    _layout(fig, height=410, legend=False, margin={"l": 118, "r": 78, "t": 44, "b": 110})
    fig.update_xaxes(tickangle=-25, tickfont=dict(size=10, color=SLATE), automargin=True)
    fig.update_yaxes(tickfont=dict(size=10, color=SLATE), automargin=True)
    return fig


def category_box_chart(df: pd.DataFrame, col: str, top_n: int = 8) -> go.Figure:
    d = df.dropna(subset=[col, "prix_mad"]).copy()
    top = d[col].value_counts().head(top_n).index.tolist()
    d = d[d[col].isin(top)]
    colors = [AMBER, CYAN, EMERALD, ROSE, "#a78bfa", "#fb923c", "#22d3ee", "#facc15"]
    labels = {"marque": "marque", "energie": "énergie", "boite_vitesses": "boîte de vitesses",
              "region": "région", "ville": "ville"}
    fig = go.Figure()
    for i, cat in enumerate(top):
        vals = d.loc[d[col] == cat, "prix_mad"]
        fig.add_trace(go.Box(y=vals, name=str(cat), marker_color=colors[i % len(colors)],
                             boxmean=True, marker_size=3, line=dict(width=1.4)))
    fig.update_layout(title=dict(text=f"Prix médian par {labels.get(col, col)} (top {top_n} modalités)",
                                 font=dict(size=13, color=TEXT), x=0, xanchor="left"))
    _layout(fig, height=410, legend=False, yaxis=dict(title="Prix (MAD)", tickformat=",.0f"),
            margin={"l": 62, "r": 20, "t": 44, "b": 100})
    fig.update_xaxes(tickangle=-25, tickfont=dict(size=10, color=SLATE), automargin=True)
    return fig


def price_position_gauge(prix: float, lo: float, hi: float, national_median: float) -> go.Figure:
    top = max(prix, hi, national_median) * 1.25
    fig = go.Figure(go.Indicator(
        mode="gauge+number+delta",
        value=prix,
        number=dict(suffix=" MAD", font=dict(size=26, family=FONT, color=TEXT), valueformat=",.0f"),
        delta=dict(reference=national_median, valueformat=",.0f", suffix=" MAD",
                   increasing=dict(color=AMBER), decreasing=dict(color=CYAN),
                   font=dict(family=FONT, size=13)),
        gauge=dict(
            axis=dict(range=[0, top], tickformat=",.0f", tickfont=dict(color=SLATE, size=9)),
            bar=dict(color=AMBER, thickness=0.28),
            bgcolor="rgba(255,255,255,0.03)",
            borderwidth=0,
            steps=[dict(range=[max(lo, 0), min(hi, top)], color="rgba(6,182,212,0.16)")],
            threshold=dict(line=dict(color=CYAN, width=2), thickness=0.75, value=national_median),
        ),
        title=dict(text="Positionnement vs marché national", font=dict(size=13, color=TEXT, family=FONT)),
    ))
    _layout(fig, height=270, legend=False, margin={"l": 20, "r": 20, "t": 50, "b": 10})
    return fig


def segment_mae_chart(seg_rows: pd.DataFrame) -> go.Figure:
    d = seg_rows.sort_values("mae", ascending=True)
    fig = go.Figure(go.Bar(
        x=d["mae"], y=d["segment"], orientation="h", marker_color=CYAN,
        customdata=d[["n"]].to_numpy(),
        text=[f"{_fr(v)} MAD ({int(n)} ann.)" for v, n in zip(d["mae"], d["n"])],
        textposition="outside", textfont=dict(size=10, color=SLATE), cliponaxis=False,
        hovertemplate="%{y} · MAE %{x:,.0f} MAD · %{customdata[0]} annonces<extra></extra>"))
    fig.update_layout(title=dict(text="MAE hold-out par segment", font=dict(size=13, color=TEXT),
                                 x=0, xanchor="left"))
    _layout(fig, height=max(300, 34 * len(d) + 120), margin={"l": 170, "r": 165, "t": 44, "b": 76},
            legend=False, xaxis=dict(title="MAE (MAD)", tickformat=",.0f"))
    return fig
