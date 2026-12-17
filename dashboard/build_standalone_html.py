"""
Генератор автономного интерактивного аналитического дашборда `dashboard/dashboard_standalone.html`
в 6 разрезах (Plotly + HTML/JS вкладки, работает без сервера в любом браузере).
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import plotly.io as pio
from plotly.subplots import make_subplots

PROJECT_DIR = Path(__file__).resolve().parent.parent
PROC_DIR = PROJECT_DIR / "data" / "processed"
OUT_DIR = PROJECT_DIR / "outputs"
HTML_PATH = PROJECT_DIR / "dashboard" / "dashboard_standalone.html"

CLUSTER_COLORS = {
    "К1: Постиндустриальные развитые (старение и низкий СКР)": "#1B365D",
    "К2: Переходные экономики (средний этап демографического перехода)": "#2A9D8F",
    "К3: Молодые развивающиеся (высокая рождаемость и нагрузка)": "#D95F43",
}


def main() -> None:
    panel = pd.read_parquet(PROC_DIR / "dashboard_panel.parquet")
    clusters = pd.read_csv(PROC_DIR / "country_clusters.csv")
    nlp = pd.read_csv(PROC_DIR / "nlp_topics.csv")
    summary = json.loads((OUT_DIR / "metrics_summary.json").read_text(encoding="utf-8"))

    # --- Разрез 1: Интерактивная карта мира (Choropleth) ---
    fig1 = px.choropleth(
        clusters,
        locations="country_code",
        color="cluster_name",
        hover_name="country_name",
        hover_data={
            "income_level": True,
            "gdp_per_capita_ppp": ":,.0f",
            "life_expectancy": ":.1f",
            "who_hale": ":.1f",
            "fertility_total": ":.2f",
            "pop_65plus": ":.1f",
        },
        color_discrete_map=CLUSTER_COLORS,
        projection="natural earth",
        labels={"cluster_name": "Кластер"},
        title="Разрез 1. Географическая карта 3 устойчивых социально-демографических кластеров мира (2020–2024)",
    )
    fig1.update_layout(height=510, margin=dict(l=10, r=10, t=50, b=10), legend=dict(orientation="h", y=-0.06))

    # --- Разрез 2: Демографический переход (ВВП ППС vs СКР, размер = население) ---
    fig2 = px.scatter(
        clusters.dropna(subset=["gdp_per_capita_ppp", "fertility_total", "population_total"]),
        x="gdp_per_capita_ppp",
        y="fertility_total",
        size="population_total",
        color="cluster_name",
        hover_name="country_name",
        hover_data={"life_expectancy": ":.1f", "who_hale": ":.1f", "urban_share": ":.1f", "income_level": True},
        log_x=True,
        size_max=55,
        color_discrete_map=CLUSTER_COLORS,
        title="Разрез 2. Демографический переход: ВВП на душу (ППС) и рождаемость (СКР)",
        labels={"gdp_per_capita_ppp": "ВВП на душу населения (ППС, лог. шкала)", "fertility_total": "Суммарный коэффициент рождаемости (СКР)"},
    )
    fig2.add_hline(y=2.1, line_dash="dash", line_color="#475569", annotation_text="Уровень воспроизводства населения (2.1)")
    fig2.update_layout(height=520, legend=dict(orientation="h", y=-0.16))

    # --- Разрез 3: Группы риска (Доля 65+ vs Младенческая смертность ВОЗ) + распределение по кластерам ---
    clusters["risk_group"] = np.select(
        [clusters["risk_aging_depop"] == 1, clusters["risk_high_pressure"] == 1],
        ["Риск А: старение и депопуляция", "Риск Б: выс. дет. смертность и давление"],
        default="Без критического риска",
    )
    fig3a = px.scatter(
        clusters,
        x="pop_65plus",
        y="who_infant_mortality",
        color="risk_group",
        size="dependency_ratio",
        hover_name="country_name",
        hover_data={"fertility_total": ":.2f", "pop_growth_pct": ":.2f", "gdp_per_capita_ppp": ":,.0f", "cluster_name": True},
        color_discrete_map={
            "Риск А: старение и депопуляция": "#1B365D",
            "Риск Б: выс. дет. смертность и давление": "#D95F43",
            "Без критического риска": "#94A3B8",
        },
        title="Разрез 3А. Матрица рисков: старение (65+) vs младенческая смертность (ВОЗ)",
        labels={"pop_65plus": "Доля населения 65+, %", "who_infant_mortality": "Младенческая смертность ВОЗ (на 1000)"},
    )
    fig3a.add_vline(x=14, line_dash="dash", line_color="#1B365D", annotation_text="Порог старения (14%)")
    fig3a.add_hline(y=30, line_dash="dash", line_color="#D95F43", annotation_text="Порог дет. смертн. (30)")
    fig3a.update_layout(height=470, legend=dict(orientation="h", y=-0.2))

    ct_rk = pd.crosstab(clusters["cluster_name"], clusters["risk_group"]).reset_index()
    short_cl = {
        "К1: Постиндустриальные развитые (старение и низкий СКР)": "К1: Развитые (n=78)",
        "К2: Переходные экономики (средний этап демографического перехода)": "К2: Переходные (n=77)",
        "К3: Молодые развивающиеся (высокая рождаемость и нагрузка)": "К3: Молодые (n=52)",
    }
    ct_rk["cluster_short"] = ct_rk["cluster_name"].map(short_cl).fillna(ct_rk["cluster_name"])
    fig3b = go.Figure()
    for col_nm, clr in [
        ("Риск А: старение и депопуляция", "#1B365D"),
        ("Риск Б: выс. дет. смертность и давление", "#D95F43"),
        ("Без критического риска", "#CBD5E1"),
    ]:
        if col_nm in ct_rk.columns:
            fig3b.add_bar(
                name=col_nm, x=ct_rk["cluster_short"], y=ct_rk[col_nm],
                marker_color=clr, text=ct_rk[col_nm], textposition="inside",
            )
    fig3b.update_layout(
        barmode="stack", height=470, yaxis_title="Число стран",
        title="Разрез 3Б. Соотношение групп риска и кластеров (Риск А ∩ Риск Б = 0)",
        legend=dict(orientation="h", y=-0.2),
    )

    # --- Разрез 4: Обоснование выбора k=3 (Силуэт + Локоть + Устойчивость) + Проверка гипотезы ---
    k_stab_df = pd.DataFrame(summary["clustering"]["k_stability_2_7"])
    fig4k = make_subplots(specs=[[{"secondary_y": True}]])
    fig4k.add_trace(
        go.Scatter(
            x=k_stab_df["k"], y=k_stab_df["Silhouette"], mode="lines+markers+text",
            name="Silhouette (↑)", line=dict(color="#1B365D", width=3),
            text=[f"{v:.3f}" for v in k_stab_df["Silhouette"]], textposition="top center",
        ),
        secondary_y=False,
    )
    fig4k.add_trace(
        go.Scatter(
            x=k_stab_df["k"], y=k_stab_df["ARI_m2y"], mode="lines+markers+text",
            name="Устойчивость ARI −2г (↑)", line=dict(color="#2A9D8F", width=3),
            text=[f"{v:.3f}" for v in k_stab_df["ARI_m2y"]], textposition="bottom center",
        ),
        secondary_y=False,
    )
    fig4k.add_trace(
        go.Scatter(
            x=k_stab_df["k"], y=k_stab_df["Inertia"], mode="lines+markers",
            name="Inertia / Метод локтя (↓)", line=dict(color="#D95F43", width=2, dash="dot"),
        ),
        secondary_y=True,
    )
    fig4k.add_vline(x=3, line_dash="dash", line_color="#1B365D", annotation_text="Оптимум k=3 в [3; 7]")
    fig4k.add_vrect(x0=2.7, x1=7.3, fillcolor="#2A9D8F", opacity=0.06, line_width=0)
    fig4k.update_layout(
        height=390,
        title="Обоснование выбора k = 3 (почему не 4–5): Силуэт, Устойчивость ARI (−2 года) и Метод локтя в диапазоне [3; 7]",
        xaxis=dict(title="Число кластеров k", dtick=1),
        legend=dict(orientation="h", y=-0.22),
    )
    fig4k.update_yaxes(title_text="Silhouette / ARI (−2 года)", range=[0.15, 1.08], secondary_y=False)
    fig4k.update_yaxes(title_text="Inertia (WCSS)", secondary_y=True)

    inc_order = ["High income", "Upper middle income", "Lower middle income", "Low income"]
    ct = pd.crosstab(clusters["cluster_name"], clusters["income_level"]).reindex(columns=inc_order, fill_value=0)
    fig4a = px.imshow(
        ct, text_auto=True, color_continuous_scale="YlGnBu", aspect="auto",
        title=f"Разрез 4А. Сопряжённость: Кластеры × Доход ВБ (ARI={summary['clustering']['income_ari']:.2f}, NMI={summary['clustering']['income_nmi']:.2f})",
        labels=dict(x="Группа дохода ВБ", y="Выявленный кластер", color="Стран"),
    )
    fig4a.update_layout(height=420)

    v = summary["clustering"]["pca_var_explained_pct"]
    fig4b = px.scatter(
        clusters, x="pca_1", y="pca_2", color="cluster_name",
        hover_name="country_name", text="country_code",
        color_discrete_map=CLUSTER_COLORS,
        title=f"Разрез 4Б. PCA-проекция кластеров ({v[2]:.1f}% объяснённой дисперсии)",
        labels={"pca_1": f"PC1 ({v[0]:.1f}%)", "pca_2": f"PC2 ({v[1]:.1f}%)"},
    )
    fig4b.update_traces(textposition="top center", textfont_size=8)
    fig4b.update_layout(height=420, legend=dict(orientation="h", y=-0.2))

    # --- Разрез 5: Многолетняя динамика 2000–2024 ---
    tr_fer = panel.dropna(subset=["cluster_name"]).groupby(["year", "cluster_name"], as_index=False)["fertility_total"].median()
    fig5a = px.line(
        tr_fer, x="year", y="fertility_total", color="cluster_name", markers=True,
        color_discrete_map=CLUSTER_COLORS,
        title="Разрез 5А. Динамика СКР по кластерам за 2000–2024 гг. (медиана)",
        labels={"year": "Год", "fertility_total": "СКР (рожд./жен.)"},
    )
    fig5a.add_hline(y=2.1, line_dash="dash", line_color="#475569", annotation_text="Порог воспроизводства (2.1)")
    fig5a.update_layout(height=420, legend=dict(orientation="h", y=-0.22))

    tr_le = panel.dropna(subset=["cluster_name"]).groupby(["year", "cluster_name"], as_index=False)["life_expectancy"].median()
    fig5b = px.line(
        tr_le, x="year", y="life_expectancy", color="cluster_name", markers=True,
        color_discrete_map=CLUSTER_COLORS,
        title="Разрез 5Б. Динамика ожидаемой продолжительности жизни (2000–2024)",
        labels={"year": "Год", "life_expectancy": "Продолжительность жизни, лет"},
    )
    fig5b.update_layout(height=420, legend=dict(orientation="h", y=-0.22))

    # --- Разрез 6: Качество долголетия ВОЗ (HALE) и NLP-повестка OpenAlex ---
    hale_grp = clusters.groupby("cluster_name", as_index=False)[["who_hale", "unhealthy_life_years"]].median()
    fig6a = go.Figure()
    fig6a.add_bar(name="Здоровые годы жизни (WHO HALE)", x=hale_grp["cluster_name"], y=hale_grp["who_hale"], marker_color="#2A9D8F")
    fig6a.add_bar(name="Годы с утратой здоровья (ОПЖ − HALE)", x=hale_grp["cluster_name"], y=hale_grp["unhealthy_life_years"], marker_color="#D95F43")
    fig6a.update_layout(
        barmode="stack", height=430, yaxis_title="Лет",
        title="Разрез 6А. Структура долголетия по данным ВОЗ (HALE vs годы с утратой здоровья)",
        legend=dict(orientation="h", y=-0.25),
    )

    nlp_cnt = nlp["nmf_topic_label"].value_counts().reset_index()
    nlp_cnt.columns = ["Тема NMF", "Документов"]
    fig6b = px.bar(
        nlp_cnt, y="Тема NMF", x="Документов", orientation="h",
        color_discrete_sequence=["#2E6B9E"],
        title=f"Разрез 6Б. Тематическая структура научных текстов OpenAlex (n={len(nlp)}, TF-IDF + NMF)",
    )
    fig6b.update_layout(height=430)

    def to_div(fig, include_js=False):
        return pio.to_html(fig, full_html=False, include_plotlyjs=True if include_js else False)

    # Встраиваем world_110m.json прямо в HTML для 100% автономной работы карты без Интернета
    topo_path = PROJECT_DIR / "dashboard" / "world_110m.json"
    topo_script = ""
    if topo_path.exists():
        topo_json = topo_path.read_text(encoding="utf-8")
        topo_script = (
            "<script>"
            "window.PlotlyGeoAssets = window.PlotlyGeoAssets || {topojson: {}};"
            "window.PlotlyGeoAssets.topojson = window.PlotlyGeoAssets.topojson || {};"
            f'window.PlotlyGeoAssets.topojson["world_110m"] = {topo_json};'
            "</script>"
        )

    s = summary
    html = f"""<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Аналитический дашборд — Демографические закономерности (ТОБД)</title>
  <style>
    body {{ font-family: 'Segoe UI', Arial, sans-serif; margin: 0; background: #F8FAFC; color: #0F172A; }}
    header {{ background: #1B365D; color: white; padding: 20px 32px; }}
    header h1 {{ margin: 0 0 6px 0; font-size: 22px; }}
    header p {{ margin: 0; font-size: 13px; color: #CBD5E1; }}
    .container {{ max-width: 1380px; margin: 0 auto; padding: 20px 24px 40px; }}
    .kpi-grid {{ display: grid; grid-template-columns: repeat(5, 1fr); gap: 14px; margin-bottom: 20px; }}
    .kpi {{ background: white; border: 1px solid #E2E8F0; border-radius: 10px; padding: 14px 16px; box-shadow: 0 1px 2px rgba(0,0,0,0.04); }}
    .kpi .label {{ font-size: 12px; color: #64748B; margin-bottom: 6px; }}
    .kpi .val {{ font-size: 24px; font-weight: 700; color: #1B365D; }}
    .kpi .sub {{ font-size: 11px; color: #2A9D8F; margin-top: 4px; }}
    .tabs {{ display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 16px; }}
    .tab-btn {{ background: white; border: 1px solid #CBD5E1; border-radius: 8px; padding: 10px 16px; cursor: pointer; font-weight: 600; color: #334155; font-size: 13px; }}
    .tab-btn.active {{ background: #1B365D; color: white; border-color: #1B365D; }}
    .panel {{ display: none; background: white; border: 1px solid #E2E8F0; border-radius: 12px; padding: 20px; }}
    .panel.active {{ display: block; }}
    .note {{ background: #F1F5F9; border-left: 4px solid #2A9D8F; padding: 12px 16px; border-radius: 6px; font-size: 13px; margin-top: 14px; line-height: 1.5; }}
    .two-col {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }}
    @media (max-width: 960px) {{ .kpi-grid {{ grid-template-columns: repeat(2, 1fr); }} .two-col {{ grid-template-columns: 1fr; }} }}
  </style>
  {topo_script}
</head>
<body>
  <header>
    <h1>Интерактивный аналитический дашборд: социально-групповые закономерности мировой демографии (2000–2024)</h1>
    <p>Финансовый университет | Курсовой проект по ТОБД (CRISP-DM) | Эркола И.Э., ИД24-3 | Источники: World Bank WDI, WB/UN XML, WHO GHO JSON API, OpenAlex NLP</p>
  </header>
  <div class="container">
    <div class="kpi-grid">
      <div class="kpi"><div class="label">Стран и территорий</div><div class="val">{s['sample']['clustered_countries_2020_2024']}</div><div class="sub">Критерий ≥ 150 выполнен</div></div>
      <div class="kpi"><div class="label">Выявлено кластеров (k ∈ [3; 7])</div><div class="val">{s['clustering']['k_opt']}</div><div class="sub">Макс. Силуэт 0.357 и ARI −2г = {s['clustering']['stability_minus_2y']['ari']:.3f}</div></div>
      <div class="kpi"><div class="label">Значимых признаков</div><div class="val">{s['clustering']['kruskal_significant_count']} / 12</div><div class="sub">Крускал–Уоллис p &lt; 0.001</div></div>
      <div class="kpi"><div class="label">Риск А (старение/депоп.)</div><div class="val">{s['risks']['risk_a_count']} страны</div><div class="sub">{s['risks']['risk_a_pct']}% · К1: 61, К2: 2 (∩ Риск Б = 0)</div></div>
      <div class="kpi"><div class="label">Риск Б (дет. смертн.)</div><div class="val">{s['risks']['risk_b_count']} страна</div><div class="sub">{s['risks']['risk_b_pct']}% · 100% в К3 (∩ Риск А = 0)</div></div>
    </div>

    <div class="tabs">
      <button class="tab-btn active" onclick="openTab('t1', this)">1. Карта кластеров</button>
      <button class="tab-btn" onclick="openTab('t2', this)">2. Демографический переход</button>
      <button class="tab-btn" onclick="openTab('t3', this)">3. Группы риска</button>
      <button class="tab-btn" onclick="openTab('t4', this)">4. Проверка гипотезы</button>
      <button class="tab-btn" onclick="openTab('t5', this)">5. Динамика 2000–2024</button>
      <button class="tab-btn" onclick="openTab('t6', this)">6. ВОЗ HALE и NLP</button>
    </div>

    <div id="t1" class="panel active">
      {to_div(fig1, include_js=True)}
      <div class="note"><b>Обоснование выбора (Choropleth):</b> высокая пространственная информационная ёмкость — наглядно отображает макрорегиональную локализацию кластеров (стареющий постиндустриальный пояс Европы и Восточной Азии и пояс демографического давления в Тропической Африке).</div>
    </div>

    <div id="t2" class="panel">
      {to_div(fig2)}
      <div class="note"><b>Обоснование выбора (Пузырьковая диаграмма с лог-шкалой):</b> одновременно кодирует 4 измерения (ВВП ППС, СКР, численность населения и кластер), выявляя нелинейный порог падения рождаемости ниже уровня воспроизводства 2.1.</div>
    </div>

    <div id="t3" class="panel">
      <div class="two-col">
        <div>{to_div(fig3a)}</div>
        <div>{to_div(fig3b)}</div>
      </div>
      <div class="note"><b>Уточнение по группам риска (63 + 41 = 104 уникальные страны, пересечение = 0):</b> Риск А и Риск Б не пересекаются (взаимоисключающие критерии) и являются почти чистыми подмножествами полярных кластеров — <b>61 из 63 стран Риска А (96.8%)</b> входят в К1 (ещё 2 пограничные — в К2, 0 в К3), а <b>все 41 страна Риска Б (100%)</b> входят в К3 (0 в К1 и К2). Оставшиеся 103 страны не попадают в критические зоны риска.</div>
    </div>

    <div id="t4" class="panel">
      <div>{to_div(fig4k)}</div>
      <div class="two-col" style="margin-top: 12px;">
        <div>{to_div(fig4a)}</div>
        <div>{to_div(fig4b)}</div>
      </div>
      <div class="note"><b>Почему выбрано k = 3, а не 4–5:</b> в допустимом диапазоне [3; 7] значение k = 3 одновременно даёт максимум Силуэта (<b>0.357</b> против 0.293 при k=4 и 0.260 при k=5), максимум Calinski–Harabasz (211.8), минимум Davies–Bouldin (1.010), главный излом Inertia (метод локтя) и максимальную временную устойчивость при сдвиге на −2 года (<b>ARI = 0.955</b> против провала до <b>0.463</b> при k=4 и 0.868 при k=5). <b>Вывод по аналитической гипотезе:</b> подтверждается <b>частично</b> (χ² = {s['clustering']['income_chi2']}, V Крамера = 0,681, NMI = {s['clustering']['income_nmi']:.2f}) — высокий доход в К1 сопровождается старением и естественной убылью (−0.29).</div>
    </div>

    <div id="t5" class="panel">
      <div class="two-col">
        <div>{to_div(fig5a)}</div>
        <div>{to_div(fig5b)}</div>
      </div>
      <div class="note"><b>Обоснование выбора (Многосерийные линейные графики):</b> оптимальны для отслеживания 25-летней траектории демографического перехода, сближения кластеров по СКР и кратковременного провала продолжительности жизни в период пандемии COVID-19 (2020–2021 гг.).</div>
    </div>

    <div id="t6" class="panel">
      <div class="two-col">
        <div>{to_div(fig6a)}</div>
        <div>{to_div(fig6b)}</div>
      </div>
      <div class="note"><b>Обоснование выбора (Стековые и горизонтальные столбчатые диаграммы):</b> позволяют одновременно оценить вклад независимых данных ВОЗ (разрыв между общей ОПЖ и здоровой ОПЖ — ~8–11 лет с утратой здоровья) и структуру текстовой повестки OpenAlex ({s['nlp']['total_docs']} публикаций, 5 тем NMF).</div>
    </div>
  </div>
  <script>
    function openTab(id, btn) {{
      document.querySelectorAll('.panel').forEach(p => p.classList.remove('active'));
      document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
      document.getElementById(id).classList.add('active');
      btn.classList.add('active');
      window.dispatchEvent(new Event('resize'));
    }}
  </script>
</body>
</html>
"""
    HTML_PATH.write_text(html, encoding="utf-8")
    print(f"Автономный дашборд создан: {HTML_PATH} ({HTML_PATH.stat().st_size / 1024:.1f} КБ)")


if __name__ == "__main__":
    main()
