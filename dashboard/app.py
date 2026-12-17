"""
Интерактивный аналитический дашборд (Streamlit + Plotly) в 6 разрезах.
Курсовой проект по ТОБД: «Исследование демографических данных для обнаружения социально-групповых закономерностей».

Запуск:
    streamlit run dashboard/app.py
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

PROJECT_DIR = Path(__file__).resolve().parent.parent
PROC_DIR = PROJECT_DIR / "data" / "processed"
OUT_DIR = PROJECT_DIR / "outputs"

CLUSTER_COLORS = {
    "К1: Постиндустриальные развитые (старение и низкий СКР)": "#1B365D",
    "К2: Переходные экономики (средний этап демографического перехода)": "#2A9D8F",
    "К3: Молодые развивающиеся (высокая рождаемость и нагрузка)": "#D95F43",
}

st.set_page_config(
    page_title="Демографический анализ мира — Дашборд (ТОБД)",
    page_icon="🌍",
    layout="wide",
)


@st.cache_data
def load_data():
    panel = pd.read_parquet(PROC_DIR / "dashboard_panel.parquet")
    clusters = pd.read_csv(PROC_DIR / "country_clusters.csv")
    nlp = pd.read_csv(PROC_DIR / "nlp_topics.csv")
    summary = json.loads((OUT_DIR / "metrics_summary.json").read_text(encoding="utf-8"))
    return panel, clusters, nlp, summary


panel, clusters, nlp, summary = load_data()

# --- Заголовок ---
st.title("🌍 Социально-групповые закономерности мировой демографии (2000–2024)")
st.caption(
    "Курсовой проект по ТОБД (CRISP-DM) | Источники: World Bank WDI + WB/UN XML + WHO GHO JSON API + OpenAlex NLP | "
    "Эркола И.Э., ИД24-3"
)

# --- Боковая панель фильтров ---
st.sidebar.header("Фильтры дашборда")
all_clusters = sorted(clusters["cluster_name"].dropna().unique().tolist())
sel_clusters = st.sidebar.multiselect("Кластеры стран", all_clusters, default=all_clusters)

all_regions = sorted(clusters["region"].dropna().unique().tolist())
sel_regions = st.sidebar.multiselect("Макрорегионы ВБ", all_regions, default=all_regions)

year_range = st.sidebar.slider("Период для динамики", 2000, 2024, (2000, 2024))
map_metric = st.sidebar.selectbox(
    "Показатель на карте (Разрез 1)",
    options=[
        ("cluster_name", "Кластер страны (K-Means, k=3)"),
        ("fertility_total", "Суммарный коэффициент рождаемости (СКР)"),
        ("life_expectancy", "Ожидаемая продолжительность жизни, лет"),
        ("who_hale", "Здоровая продолжительность жизни HALE (ВОЗ), лет"),
        ("pop_65plus", "Доля населения 65+, %"),
        ("who_infant_mortality", "Младенческая смертность (ВОЗ), на 1000"),
        ("gdp_per_capita_ppp", "ВВП на душу населения (ППС), $"),
    ],
    format_func=lambda x: x[1],
)[0]

filt_c = clusters[
    clusters["cluster_name"].isin(sel_clusters) & clusters["region"].isin(sel_regions)
].copy()
filt_p = panel[
    panel["country_code"].isin(filt_c["country_code"])
    & panel["year"].between(year_range[0], year_range[1])
].copy()

# --- KPI-строка ---
overlap_cnt = int(((filt_c["risk_aging_depop"] == 1) & (filt_c["risk_high_pressure"] == 1)).sum())
k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Стран и территорий", f"{len(filt_c)}", f"из {len(clusters)} (порог ≥150)")
k2.metric("Кластеров (k ∈ [3; 7])", "3", f"Silh 0.357 · ARI −2г = {summary['clustering']['stability_minus_2y']['ari']:.3f}")
k3.metric("Медианная ОПЖ / HALE", f"{filt_c['life_expectancy'].median():.1f} / {filt_c['who_hale'].median():.1f} л.")
k4.metric("Риск А (старение/депоп.)", f"{int(filt_c['risk_aging_depop'].sum())} страны", f"{filt_c['risk_aging_depop'].mean()*100:.1f}% · ∩ Риск Б = {overlap_cnt}")
k5.metric("Риск Б (дет. смертн./нагр.)", f"{int(filt_c['risk_high_pressure'].sum())} страна", f"{filt_c['risk_high_pressure'].mean()*100:.1f}% · 100% в К3")

st.divider()

tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "1. Карта кластеров",
    "2. Демографический переход",
    "3. Группы риска и возраст",
    "4. Гипотеза «1/2/3 мир»",
    "5. Динамика 2000–2024",
    "6. Здоровье ВОЗ и NLP-повестка",
])

# === РАЗРЕЗ 1: КАРТА МИРА ===
with tab1:
    st.subheader("Разрез 1. Географическое распределение кластеров и ключевых показателей (2020–2024)")
    if map_metric == "cluster_name":
        fig_map = px.choropleth(
            filt_c,
            locations="country_code",
            color="cluster_name",
            hover_name="country_name",
            hover_data={"gdp_per_capita_ppp": ":,.0f", "life_expectancy": ":.1f", "fertility_total": ":.2f", "pop_65plus": ":.1f"},
            color_discrete_map=CLUSTER_COLORS,
            projection="natural earth",
        )
    else:
        fig_map = px.choropleth(
            filt_c,
            locations="country_code",
            color=map_metric,
            hover_name="country_name",
            hover_data={"cluster_name": True, "income_level": True, "fertility_total": ":.2f"},
            color_continuous_scale="YlGnBu",
            projection="natural earth",
        )
    fig_map.update_layout(height=540, margin=dict(l=0, r=0, t=10, b=0), legend=dict(orientation="h", y=-0.05))
    st.plotly_chart(fig_map, width="stretch")
    st.info(
        "**Обоснование визуализации (Choropleth):** максимальная информационная ёмкость для пространственных данных — "
        "позволяет мгновенно увидеть региональную кластеризацию (Европа/Восточная Азия vs Тропическая Африка) и проверить географические границы групп."
    )

# === РАЗРЕЗ 2: ДЕМОГРАФИЧЕСКИЙ ПЕРЕХОД ===
with tab2:
    st.subheader("Разрез 2. Экономическое развитие против демографического перехода")
    y_choice = st.radio(
        "Ось Y:", ["fertility_total", "life_expectancy", "who_hale"],
        format_func=lambda c: {"fertility_total": "Суммарный коэффициент рождаемости (СКР)", "life_expectancy": "Продолжительность жизни (лет)", "who_hale": "Здоровая продолжительность жизни HALE (ВОЗ)"}[c],
        horizontal=True,
    )
    fig_bub = px.scatter(
        filt_c.dropna(subset=["gdp_per_capita_ppp", y_choice, "population_total"]),
        x="gdp_per_capita_ppp",
        y=y_choice,
        size="population_total",
        color="cluster_name",
        hover_name="country_name",
        hover_data={"income_level": True, "urban_share": ":.1f", "who_infant_mortality": ":.1f"},
        log_x=True,
        size_max=55,
        color_discrete_map=CLUSTER_COLORS,
    )
    if y_choice == "fertility_total":
        fig_bub.add_hline(y=2.1, line_dash="dash", line_color="#475569", annotation_text="Уровень воспроизводства (2.1)")
    fig_bub.update_layout(height=520, xaxis_title="ВВП на душу населения (ППС, лог. шкала)", legend=dict(orientation="h", y=-0.15))
    st.plotly_chart(fig_bub, width="stretch")
    st.info(
        "**Обоснование визуализации (Bubble Chart с лог-шкалой):** кодирует одновременно 4 измерения — ВВП (X), демографический индикатор (Y), "
        "численность населения (размер) и кластер (цвет), наглядно показывая нелинейное насыщение эффекта дохода."
    )

# === РАЗРЕЗ 3: ГРУППЫ РИСКА И ВОЗРАСТНАЯ СТРУКТУРА ===
with tab3:
    st.subheader("Разрез 3. Возрастная структура и идентификация групп риска")
    c_left, c_right = st.columns([1.3, 1])
    with c_left:
        filt_c["risk_group"] = np.select(
            [filt_c["risk_aging_depop"] == 1, filt_c["risk_high_pressure"] == 1],
            ["Риск А: старение и депопуляция", "Риск Б: выс. дет. смертность и нагрузка"],
            default="Умеренный / переходный профиль",
        )
        fig_risk = px.scatter(
            filt_c,
            x="pop_65plus",
            y="who_infant_mortality",
            color="risk_group",
            size="dependency_ratio",
            hover_name="country_name",
            hover_data={"fertility_total": ":.2f", "pop_growth_pct": ":.2f", "gdp_per_capita_ppp": ":,.0f"},
            color_discrete_map={
                "Риск А: старение и депопуляция": "#1B365D",
                "Риск Б: выс. дет. смертность и нагрузка": "#D95F43",
                "Умеренный / переходный профиль": "#94A3B8",
            },
        )
        fig_risk.add_vline(x=14, line_dash="dash", line_color="#1B365D", annotation_text="Порог старения (14%)")
        fig_risk.add_hline(y=30, line_dash="dash", line_color="#D95F43", annotation_text="Порог дет. смертн. (30)")
        fig_risk.update_layout(height=470, xaxis_title="Доля населения 65+, %", yaxis_title="Младенческая смертность ВОЗ (на 1000)")
        st.plotly_chart(fig_risk, width="stretch")
    with c_right:
        risk_tab = st.radio("Показать список стран:", ["Риск А (старение/депопуляция)", "Риск Б (дет. смертность/нагрузка)"], horizontal=True)
        if risk_tab.startswith("Риск А"):
            tbl = filt_c[filt_c["risk_aging_depop"] == 1].sort_values("pop_65plus", ascending=False)[
                ["country_name", "income_level", "fertility_total", "pop_65plus", "pop_growth_pct"]
            ].round(2)
        else:
            tbl = filt_c[filt_c["risk_high_pressure"] == 1].sort_values("who_infant_mortality", ascending=False)[
                ["country_name", "income_level", "who_infant_mortality", "pop_0_14", "gdp_per_capita_ppp"]
            ].round(1)
        st.dataframe(tbl, height=400, width="stretch")

    # Соотношение групп риска и кластеров (ответ на вопрос о пересечении 63 и 41)
    ct_rk = pd.crosstab(filt_c["cluster_name"], filt_c["risk_group"]).reset_index()
    fig_rk_cl = go.Figure()
    for col_nm, clr in [
        ("Риск А: старение и депопуляция", "#1B365D"),
        ("Риск Б: выс. дет. смертность и нагрузка", "#D95F43"),
        ("Умеренный / переходный профиль", "#CBD5E1"),
    ]:
        if col_nm in ct_rk.columns:
            fig_rk_cl.add_bar(name=col_nm, x=ct_rk["cluster_name"], y=ct_rk[col_nm], marker_color=clr, text=ct_rk[col_nm], textposition="inside")
    fig_rk_cl.update_layout(
        barmode="stack", height=320, yaxis_title="Число стран",
        title=f"Распределение групп риска по кластерам (пересечение Риск А ∩ Риск Б = {overlap_cnt} стран)",
        legend=dict(orientation="h", y=-0.3),
    )
    st.plotly_chart(fig_rk_cl, width="stretch")
    st.info(
        "**Пояснение к KPI (63 + 41 = 104 уникальные страны):** группы Риск А и Риск Б не пересекаются (0 общих стран) "
        "и локализованы в полярных кластерах: 61 из 63 стран Риска А входят в К1 (ещё 2 — в К2), а все 41 страна Риска Б (100%) — в К3."
    )

# === РАЗРЕЗ 4: ПРОВЕРКА ГИПОТЕЗЫ «1/2/3 МИР» И ОБОСНОВАНИЕ k=3 ===
with tab4:
    st.subheader("Разрез 4. Обоснование выбора k = 3 (почему не 4–5) и проверка гипотезы «1/2/3 мир»")
    k_stab_df = pd.DataFrame(summary["clustering"]["k_stability_2_7"])
    fig_k = make_subplots(specs=[[{"secondary_y": True}]])
    fig_k.add_trace(
        go.Scatter(
            x=k_stab_df["k"], y=k_stab_df["Silhouette"], mode="lines+markers+text",
            name="Silhouette (↑)", line=dict(color="#1B365D", width=3),
            text=[f"{v:.3f}" for v in k_stab_df["Silhouette"]], textposition="top center",
        ),
        secondary_y=False,
    )
    fig_k.add_trace(
        go.Scatter(
            x=k_stab_df["k"], y=k_stab_df["ARI_m2y"], mode="lines+markers+text",
            name="Устойчивость ARI −2г (↑)", line=dict(color="#2A9D8F", width=3),
            text=[f"{v:.3f}" for v in k_stab_df["ARI_m2y"]], textposition="bottom center",
        ),
        secondary_y=False,
    )
    fig_k.add_trace(
        go.Scatter(
            x=k_stab_df["k"], y=k_stab_df["Inertia"], mode="lines+markers",
            name="Inertia / Локоть (↓)", line=dict(color="#D95F43", width=2, dash="dot"),
        ),
        secondary_y=True,
    )
    fig_k.add_vline(x=3, line_dash="dash", line_color="#1B365D", annotation_text="Оптимум k=3 в [3; 7]")
    fig_k.update_layout(
        height=350, xaxis=dict(title="Число кластеров k", dtick=1),
        title="Выбор числа кластеров в диапазоне [3; 7]: Силуэт, Устойчивость ARI (−2 года) и Inertia",
        legend=dict(orientation="h", y=-0.25),
    )
    fig_k.update_yaxes(title_text="Silhouette / ARI", range=[0.15, 1.08], secondary_y=False)
    fig_k.update_yaxes(title_text="Inertia (WCSS)", secondary_y=True)
    st.plotly_chart(fig_k, width="stretch")
    st.info(
        "**Почему выбрано k = 3, а не 4–5:** в допустимом диапазоне [3; 7] значение k = 3 одновременно даёт максимум Силуэта "
        "(0.357 vs 0.293 при k=4 и 0.260 при k=5), главный излом Inertia (метод локтя), минимум Davies–Bouldin (1.010) "
        "и максимальную устойчивость при сдвиге на −2 года (ARI = 0.955 vs падение до 0.463 при k=4 и 0.868 при k=5)."
    )

    col1, col2 = st.columns(2)
    with col1:
        inc_order = ["High income", "Upper middle income", "Lower middle income", "Low income"]
        ct = pd.crosstab(filt_c["cluster_name"], filt_c["income_level"]).reindex(columns=inc_order, fill_value=0)
        fig_ct = px.imshow(
            ct, text_auto=True, color_continuous_scale="YlGnBu", aspect="auto",
            labels=dict(x="Группа дохода ВБ", y="Кластер (K-Means)", color="Стран"),
        )
        fig_ct.update_layout(height=440, title=f"Сопряжённость (ARI={summary['clustering']['income_ari']:.2f}, NMI={summary['clustering']['income_nmi']:.2f})")
        st.plotly_chart(fig_ct, width="stretch")
    with col2:
        fig_pca = px.scatter(
            filt_c, x="pca_1", y="pca_2", color="cluster_name",
            hover_name="country_name", text="country_code",
            color_discrete_map=CLUSTER_COLORS,
        )
        fig_pca.update_traces(textposition="top center", textfont_size=8)
        v = summary["clustering"]["pca_var_explained_pct"]
        fig_pca.update_layout(
            height=440,
            title=f"PCA-проекция кластеров ({v[2]:.1f}% дисперсии)",
            xaxis_title=f"PC1 ({v[0]:.1f}%)",
            yaxis_title=f"PC2 ({v[1]:.1f}%)",
            showlegend=False,
        )
        st.plotly_chart(fig_pca, width="stretch")
    st.success(
        f"**Вердикт по гипотезе:** Устойчивость кластеров при сдвиге на −2 года подтверждена "
        f"(ARI = {summary['clustering']['stability_minus_2y']['ari']:.3f}, NMI = {summary['clustering']['stability_minus_2y']['nmi']:.3f}). "
        f"Гипотеза подтверждается **частично**: экономическое развитие повышает ОПЖ и HALE, но приводит к падению СКР ниже 2.1 и старению (Кластер К1)."
    )

# === РАЗРЕЗ 5: ДИНАМИКА 2000–2024 ===
with tab5:
    st.subheader("Разрез 5. Динамика демографических показателей во времени (2000–2024)")
    trend_col = st.selectbox(
        "Показатель динамики:",
        ["fertility_total", "life_expectancy", "pop_65plus", "natural_increase", "who_infant_mortality", "gdp_per_capita_ppp"],
        format_func=lambda c: {
            "fertility_total": "СКР (рождений на женщину)",
            "life_expectancy": "Ожидаемая продолжительность жизни (лет)",
            "pop_65plus": "Доля населения 65+ (%)",
            "natural_increase": "Естественный прирост (на 1000 чел.)",
            "who_infant_mortality": "Младенческая смертность ВОЗ (на 1000)",
            "gdp_per_capita_ppp": "ВВП на душу (ППС, $)",
        }[c],
    )
    tr_df = filt_p.groupby(["year", "cluster_name"], as_index=False)[trend_col].median()
    fig_tr = px.line(
        tr_df, x="year", y=trend_col, color="cluster_name", markers=True,
        color_discrete_map=CLUSTER_COLORS,
    )
    fig_tr.update_layout(height=450, xaxis_title="Год", legend=dict(orientation="h", y=-0.2))
    st.plotly_chart(fig_tr, width="stretch")

    sel_ctrys = st.multiselect(
        "Сравнить траектории отдельных стран:",
        sorted(filt_c["country_name"].unique().tolist()),
        default=[c for c in ["Russian Federation", "Germany", "Japan", "China", "India", "Nigeria", "United States"] if c in filt_c["country_name"].values],
    )
    if sel_ctrys:
        sub_c = filt_p[filt_p["country_name"].isin(sel_ctrys)]
        fig_c = px.line(sub_c, x="year", y=trend_col, color="country_name", markers=False)
        fig_c.update_layout(height=360, xaxis_title="Год")
        st.plotly_chart(fig_c, width="stretch")

# === РАЗРЕЗ 6: ЗДОРОВЬЕ ВОЗ И NLP-ПОВЕСТКА ===
with tab6:
    st.subheader("Разрез 6. Качество долголетия (ВОЗ HALE) и текстовая повестка (OpenAlex NLP)")
    col_a, col_b = st.columns(2)
    with col_a:
        hale_grp = filt_c.groupby("cluster_name", as_index=False)[["who_hale", "unhealthy_life_years"]].median()
        fig_hale = go.Figure()
        fig_hale.add_bar(name="Здоровые годы жизни (WHO HALE)", x=hale_grp["cluster_name"], y=hale_grp["who_hale"], marker_color="#2A9D8F")
        fig_hale.add_bar(name="Годы с утратой здоровья (ОПЖ − HALE)", x=hale_grp["cluster_name"], y=hale_grp["unhealthy_life_years"], marker_color="#D95F43")
        fig_hale.update_layout(barmode="stack", height=440, yaxis_title="Лет", title="Структура продолжительности жизни по кластерам", legend=dict(orientation="h", y=-0.25))
        st.plotly_chart(fig_hale, width="stretch")
    with col_b:
        nlp_cnt = nlp["nmf_topic_label"].value_counts().reset_index()
        nlp_cnt.columns = ["Тема NMF", "Документов"]
        fig_nlp = px.bar(nlp_cnt, y="Тема NMF", x="Документов", orientation="h", color_discrete_sequence=["#2E6B9E"])
        fig_nlp.update_layout(height=440, title=f"Тематическая структура корпуса OpenAlex (n={len(nlp)}, TF-IDF+NMF)")
        st.plotly_chart(fig_nlp, width="stretch")
