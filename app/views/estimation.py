"""Page Estimation — formulaire, prédiction, intervalle 80 %, historique et comparables."""

import json
import os

import pandas as pd
import streamlit as st

from core.charts import price_history_chart, price_position_gauge
from core.data import (
    app_cfg, load_cities, load_data, load_feature_importance, load_metadata, load_model,
    load_quantiles,
)
from core.domain import (
    KM_PAR_AN_MAX_DEFAULT, REFERENCE_YEAR_DEFAULT, build_feature_frame, prediction_band,
    prediction_interval,
)
from core.figures import figures
from core.predict import default_presets, estimate_price, find_comparables, region_for_city
from core.ui import callout, footer, kpi_grid, page_header, result_card, section_header

df = load_data()
meta = load_metadata()
model = load_model()
quantiles = load_quantiles()
cities = load_cities()
cfg = app_cfg()
F = figures()

if df.empty:
    st.warning("Aucune donnée chargée.")
    st.stop()

ref_year = int(meta.get("reference_year", REFERENCE_YEAR_DEFAULT))
km_max = float(meta.get("km_par_an_max", KM_PAR_AN_MAX_DEFAULT))
eur_rate = float(meta.get("eur_rate", cfg["eur_rate"]))
api_url = os.getenv("API_URL", "").strip()

page_header(
    "Phase 6 · Déploiement",
    "Estimer le prix d'un véhicule d'occasion",
    "Renseignez les caractéristiques du véhicule. Le modèle renvoie un prix affiché estimé, "
    "un intervalle de prédiction 80 % calibré sur le train et vérifié sur le hold-out "
    "(par bande de prix), ainsi que les annonces réelles comparables.",
    icon="coins",
)

# ------------------------- Exemples rapides -------------------------
presets = default_presets(df, cfg)
preset_labels = ["Saisie personnalisée"] + [p["label"] for p in presets]
# État initial cohérent : le formulaire est prérempli avec le premier exemple réel,
# et le sélecteur affiche cet exemple (plus de « Saisie personnalisée » sur un preset).
p0 = presets[0]
defaults = {
    "est_marque": p0["marque"], "est_modele": p0["modele_norm"], "est_annee": p0["annee"],
    "est_km": p0["kilometrage"], "est_energie": p0["energie"], "est_boite": p0["boite_vitesses"],
    "est_ville": p0["ville"], "est_devise": "MAD",
}
for k, v in defaults.items():
    st.session_state.setdefault(k, v)

choix_preset = st.selectbox("Exemple rapide (remplit le formulaire)", preset_labels,
                            index=preset_labels.index(p0["label"]), key="est_preset")
if choix_preset != "Saisie personnalisée" and st.session_state.get("_applied_preset") != choix_preset:
    p = next(x for x in presets if x["label"] == choix_preset)
    st.session_state["_applied_preset"] = choix_preset
    st.session_state["est_marque"] = p["marque"]
    st.session_state["est_modele"] = p["modele_norm"]
    st.session_state["est_annee"] = p["annee"]
    st.session_state["est_km"] = p["kilometrage"]
    st.session_state["est_energie"] = p["energie"]
    st.session_state["est_boite"] = p["boite_vitesses"]
    st.session_state["est_ville"] = p["ville"]
elif choix_preset == "Saisie personnalisée":
    st.session_state["_applied_preset"] = None

# ------------------------- Options réelles issues des données -------------------------
marques = sorted(df["marque"].dropna().unique().tolist())
if st.session_state.get("est_marque") not in marques:
    st.session_state["est_marque"] = marques[0]
energies = sorted(df["energie"].dropna().unique().tolist())
if st.session_state.get("est_energie") not in energies:
    st.session_state["est_energie"] = energies[0]
boites = sorted(df["boite_vitesses"].dropna().unique().tolist())
if st.session_state.get("est_boite") not in boites:
    st.session_state["est_boite"] = boites[0]
villes = sorted(df["ville"].dropna().unique().tolist())
if st.session_state.get("est_ville") not in villes:
    st.session_state["est_ville"] = villes[0]

ENERGIE_LABELS = {"LPG": "LPG (GPL)", "Electrique": "Électrique", "Hybride": "Hybride",
                  "Essence": "Essence", "Diesel": "Diesel"}

with st.container(border=True):
    c1, c2, c3 = st.columns(3)
    with c1:
        marque = st.selectbox("Marque", marques, key="est_marque")
        annee = st.number_input("Année de 1re mise en circulation", min_value=1990, max_value=2027,
                                step=1, key="est_annee")
        kilometrage = st.number_input("Kilométrage (km)", min_value=0, max_value=500000,
                                      step=1000, key="est_km")
    with c2:
        compte_modeles = df.loc[df["marque"] == marque, "modele_norm"].dropna().value_counts()
        modeles = ["Inconnu"] + sorted(compte_modeles[compte_modeles >= 2].index.tolist())
        if st.session_state.get("est_modele") not in modeles:
            st.session_state["est_modele"] = "Inconnu" if "Inconnu" in modeles else modeles[0]
        modele = st.selectbox("Modèle (famille)", modeles, key="est_modele")
        energie = st.selectbox("Énergie", energies, key="est_energie",
                               format_func=lambda v: ENERGIE_LABELS.get(v, v))
        boite = st.selectbox("Boîte de vitesses", boites, key="est_boite")
    with c3:
        ville = st.selectbox("Ville", villes, key="est_ville")
        region = region_for_city(df, ville, cities)
        st.markdown(
            f'<div class="fg-chip-row"><span class="fg-chip">Région déduite <strong>{region}</strong></span>'
            f'<span class="fg-chip">Année de référence <strong>{ref_year}</strong></span>'
            f'<span class="fg-chip">Offre <strong>{len(df):,} annonces</strong></span></div>'.replace(",", " "),
            unsafe_allow_html=True,
        )
        devise = st.radio("Devise d'affichage", ["MAD", "EUR (approx.)"], horizontal=True, key="est_devise")

    st.caption("Le prix est une estimation basée sur les annonces Avito (prix affiché, pas le prix de transaction réel).")
    submit = st.button("Estimer le prix", type="primary", key="btn_estimer")

if submit:
    try:
        prix, via_api = estimate_price(
            model=model, meta=meta, annee=int(annee), kilometrage=float(kilometrage),
            marque=marque, modele_norm=modele, energie=energie, boite_vitesses=boite,
            region=region, api_url=api_url,
        )
        lo, hi = prediction_interval(prix, quantiles)
        national_median = float(df["prix_mad"].median())
        delta = (prix - national_median) / national_median * 100 if national_median else None
        st.session_state["est_result"] = {
            "prix": prix, "lo": lo, "hi": hi, "via_api": via_api, "delta": delta,
            "marque": marque, "modele": modele, "annee": int(annee), "km": float(kilometrage),
            "energie": energie, "boite": boite, "ville": ville, "region": region,
            "devise": devise,
        }
    except Exception as exc:  # erreur affichée, jamais masquée
        st.session_state.pop("est_result", None)
        st.error(f"Erreur lors de la prédiction : {exc}")

res = st.session_state.get("est_result")
if res:
    result_card(
        prix_mad=res["prix"], interval_lo=res["lo"], interval_hi=res["hi"], devise=res["devise"],
        eur_rate=eur_rate, delta_national_pct=res["delta"],
        model_name=meta.get("model_name", "HistGradientBoosting"), via_api=res["via_api"],
    )
    # V4 : bande et couverture du segment de prix de CETTE prédiction (logique partagée).
    bande_res = prediction_band(res["prix"], quantiles)
    couv_bande = next((b for b in quantiles.get("couverture_80_par_bande_holdout", [])
                       if bande_res and b["libelle"] == bande_res["libelle"]), None)
    if couv_bande:
        txt_couv = (f"Couverture observée sur le hold-out pour cette bande de prix "
                    f"({couv_bande['libelle']}) : {couv_bande['couverture'] * 100:.1f} % "
                    f"(n = {couv_bande['n']:,} ; globale {F['couverture_80_pct']:.1f} %).".replace(",", " "))
    else:
        txt_couv = f"Couverture observée sur le hold-out : {F['couverture_80_pct']:.1f} %."
    st.caption(
        "Intervalle 80 % calibré sur les résidus out-of-fold du train, par bande de prix prédite "
        f"(méthode : {quantiles.get('protocole', 'calibration non renseignée')}). "
        f"{txt_couv} Offsets asymétriques : l'erreur croît avec le prix."
    )
    export = {
        "prix_mad_estime": round(res["prix"], 2),
        "intervalle_80_mad": {"bas_mad": round(res["lo"], 2), "haut_mad": round(res["hi"], 2)},
        "vehicule": {
            "marque": res["marque"], "modele_norm": res["modele"], "annee": res["annee"],
            "kilometrage": res["km"], "energie": res["energie"],
            "boite_vitesses": res["boite"], "ville": res["ville"], "region": res["region"],
        },
        "modele": meta.get("model_name"), "reference_year": ref_year,
        "couverture_80_bande": (couv_bande or {}).get("couverture"),
    }
    st.download_button(
        "Télécharger cette estimation (JSON)",
        data=json.dumps(export, ensure_ascii=False, indent=2),
        file_name="estimation_autovalue.json",
        mime="application/json",
        key="btn_export_estimation",
    )

    # ---------- Explicabilité locale (audit O1) ----------
    with st.expander("Pourquoi ce prix ? — facteurs contributifs (SHAP local)"):
        try:
            import numpy as np
            import shap
            noyau = getattr(model, "regressor_", model)
            pre = noyau.named_steps["pre"]
            reg = noyau.named_steps["reg"]
            ligne = build_feature_frame(
                annee=res["annee"], kilometrage=res["km"], marque=res["marque"],
                modele_norm=res["modele"], energie=res["energie"],
                boite_vitesses=res["boite"], region=res["region"],
                reference_year=ref_year, km_par_an_max=km_max)
            X_t = pre.transform(ligne)
            noms = list(meta.get("num_features", [])) + list(
                pre.named_transformers_["cat"].named_steps["onehot"].get_feature_names_out(
                    meta.get("cat_features", [])))
            valeurs = np.asarray(shap.TreeExplainer(reg).shap_values(X_t, check_additivity=False))
            if valeurs.ndim == 3:
                valeurs = valeurs[:, :, 0]
            paires = sorted(zip(noms, valeurs[0]), key=lambda p: abs(float(p[1])), reverse=True)[:6]
            expl = pd.DataFrame(
                [{"Variable": n, "Contribution (log1p)": round(float(v), 4),
                  "Effet": "prix plus élevé" if v > 0 else "prix plus bas"} for n, v in paires])
            st.dataframe(expl, hide_index=True)
            st.caption("Contributions locales en espace log1p (modèle à cible transformée) : "
                       "une valeur positive pousse l'estimation vers le haut.")
        except Exception as exc:
            st.caption(f"Explication locale indisponible ({type(exc).__name__}). Importance globale :")
            imp = load_feature_importance()
            if not imp.empty:
                st.dataframe(imp.head(6).rename(columns={"variable": "Variable", "importance": "Baisse R²"}),
                             hide_index=True)

    st.write("")
    section_header(
        "Lecture du résultat",
        "Positionnement vs marché et historique par millésime",
        "Allure réelle des prix pour la marque / le modèle sélectionnés ; le losange cyan marque votre estimation.",
        icon="chart",
    )
    gcol, hcol = st.columns([1, 1.55])
    with gcol:
        st.plotly_chart(
            price_position_gauge(res["prix"], res["lo"], res["hi"], float(df["prix_mad"].median())),
            theme=None, config={"displayModeBar": False},
        )
        st.caption("Trait cyan = prix médian national · bande = intervalle 80 % · Δ = écart au national.")
    with hcol:
        fig_hist = price_history_chart(
            df, reference_year=ref_year, marque=res["marque"], modele=res["modele"],
            selected_year=res["annee"], estimated_price=res["prix"],
        )
        st.plotly_chart(fig_hist, theme=None, config={"displayModeBar": False})

    # ------------------------- Comparables réels -------------------------
    section_header(
        "Annonces comparables",
        "Ce que proposent réellement des véhicules proches",
        "Même marque/modèle (si renseigné), année ±3 ans, triés par proximité d'année et de kilométrage.",
        icon="target",
    )
    comp = find_comparables(
        df, marque=res["marque"], modele_norm=res["modele"], annee=res["annee"],
        kilometrage=res["km"], energie=res["energie"], boite_vitesses=res["boite"], n=6,
    )
    if comp.empty:
        callout("Aucune annonce comparable trouvée pour ces critères exacts. Élargissez le modèle ou l'année.",
                kind="warn")
    else:
        comp_view = comp.copy()
        comp_view = comp_view.rename(columns={
            "marque": "Marque", "modele_norm": "Modèle", "annee": "Année", "kilometrage": "Kilométrage",
            "energie": "Énergie", "boite_vitesses": "Boîte", "region": "Région",
            "prix_mad": "Prix annoncé (MAD)", "lien": "Annonce", "_criteres": "Critères",
        })
        comp_view["Année"] = pd.to_numeric(comp_view["Année"], errors="coerce").astype("Int64")
        comp_view["Kilométrage"] = pd.to_numeric(comp_view["Kilométrage"], errors="coerce").round(0).astype("Int64")
        comp_view["Prix annoncé (MAD)"] = pd.to_numeric(comp_view["Prix annoncé (MAD)"], errors="coerce").round(0).astype("Int64")
        st.dataframe(
            comp_view, hide_index=True,
            column_config={
                "Prix annoncé (MAD)": st.column_config.NumberColumn(format="%,d"),
                "Annonce": st.column_config.LinkColumn(display_text="Voir l'annonce ↗"),
            },
        )
        st.caption(f"Critères retenus : {comp['_criteres'].iloc[0]} (élargissement graduel si aucun "
                   "comparable exact). Médiane de ces comparables : "
                   f"{comp['prix_mad'].median():,.0f} MAD. Liens vers les annonces Avito d'origine.".replace(",", " "))

callout(
    f"Estimation indicative : prix affiché ≠ prix de transaction. Le modèle explique {F['r2'] * 100:.0f} % de la "
    f"variance brute des prix (R² log1p {F['r2_log']:.3f}) ; l'intervalle 80 % est plus fiable qu'un chiffre "
    f"unique. Les marques inconnues ({F['marque_manquante_pct']:.0f} % des annonces) sont traitées par la "
    "catégorie « Inconnu ».",
    kind="warn", title="Limites à garder en tête",
)
footer()
