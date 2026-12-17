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
        title="Разрез 1. Географическая карта 3 устойчивых социально-демографических кластеров мира (2020–2024)",
    )
    fig1.update_layout(height=540, margin=dict(l=10, r=10, t=55, b=10), legend=dict(orientation="h", y=-0.06))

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

    # --- Разрез 3: Группы риска (Доля 65+ vs Младенческая смертность ВОЗ) ---
    clusters["risk_group"] = np.select(
        [clusters["risk_aging_depop"] == 1, clusters["risk_high_pressure"] == 1],
        ["Риск А: старение и депопуляция", "Риск Б: выс. дет. смертность и давление"],
        default="Умеренный / переходный профиль",
    )
    fig3 = px.scatter(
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
            "Умеренный / переходный профиль": "#94A3B8",
        },
        title="Разрез 3. Матрица демографических рисков: старение (65+) vs младенческая смертность (ВОЗ)",
        labels={"pop_65plus": "Доля населения 65+, %", "who_infant_mortality": "Младенческая смертность ВОЗ (на 1000)"},
    )
    fig3.add_vline(x=14, line_dash="dash", line_color="#1B365D", annotation_text="Порог старения (14%)")
    fig3.add_hline(y=30, line_dash="dash", line_color="#D95F43", annotation_text="Порог выс. дет. смертности (30)")
    fig3.update_layout(height=520, legend=dict(orientation="h", y=-0.16))

    # --- Разрез 4: Проверка гипотезы «1/2/3 мир» (Кластеры × Доход ВБ + PCA) ---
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
    fig4b.update_layout(height=460, legend=dict(orientation="h", y=-0.16))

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
</head>
<body>
  <header>
    <h1>Интерактивный аналитический дашборд: социально-групповые закономерности мировой демографии (2000–2024)</h1>
    <p>Финансовый университет | Курсовой проект по ТОБД (CRISP-DM) | Эркола И.Э., ИД24-3 | Источники: World Bank WDI, WB/UN XML, WHO GHO JSON API, OpenAlex NLP</p>
  </header>
  <div class="container">
    <div class="kpi-grid">
      <div class="kpi"><div class="label">Стран в кластеризации</div><div class="val">{s['sample']['clustered_countries_2020_2024']}</div><div class="sub">Критерий ≥ 150 выполнен</div></div>
      <div class="kpi"><div class="label">Выявлено кластеров</div><div class="val">{s['clustering']['k_opt']}</div><div class="sub">Устойчивость −2г: ARI = {s['clustering']['stability_minus_2y']['ari']:.3f}</div></div>
      <div class="kpi"><div class="label">Значимых признаков</div><div class="val">{s['clustering']['kruskal_significant_count']} / 12</div><div class="sub">Крускал–Уоллис p &lt; 0.001</div></div>
      <div class="kpi"><div class="label">Риск А (старение/депоп.)</div><div class="val">{s['risks']['risk_a_count']} стран</div><div class="sub">{s['risks']['risk_a_pct']}% выборки</div></div>
      <div class="kpi"><div class="label">Риск Б (дет. смертн.)</div><div class="val">{s['risks']['risk_b_count']} стран</div><div class="sub">{s['risks']['risk_b_pct']}% выборки</div></div>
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
      <div class="note"><b>Обоснование выбора (Choropleth):</b> высокая пространственная информационная ёмкость — мгновенно показывает макрорегиональную локализацию кластеров (стареющий постиндустриальный пояс Европы/Вост. Азии и пояс демографического давления в Тропической Африке).</div>
    </div>

    <div id="t2" class="panel">
      {to_div(fig2)}
      <div class="note"><b>Обоснование выбора (Пузырьковая диаграмма с лог-шкалой):</b> одновременно кодирует 4 измерения (ВВП ППС, СКР, численность населения и кластер), выявляя нелинейный порог падения рождаемости ниже уровня воспроизводства 2.1.</div>
    </div>

    <div id="t3" class="panel">
      {to_div(fig3)}
      <div class="note"><b>Обоснование выбора (Матрица рисков с пороговыми линиями):</b> разделяет диаметрально противоположные угрозы — <b>Риск А</b> ({s['risks']['risk_a_count']} стран: старение ≥14% и низкий СКР) и <b>Риск Б</b> ({s['risks']['risk_b_count']} стран: младенческая смертность ≥30 и доля детей ≥35%), формируя основу для адресной социальной политики.</div>
    </div>

    <div id="t4" class="panel">
      <div class="two-col">
        <div>{to_div(fig4a)}</div>
        <div>{to_div(fig4b)}</div>
      </div>
      <div class="note"><b>Вердикт по аналитической гипотезе:</b> гипотеза «1/2/3 мира» подтверждается <b>частично</b>. Кластеры статистически связаны с доходом ВБ (χ² = {s['clustering']['income_chi2']}, NMI = {s['clustering']['income_nmi']:.2f}), однако высокий доход не означает «благоприятного воспроизводства»: наиболее развитый кластер К1 находится в зоне старения и депопуляции, а страны со средним доходом (К2) уже сблизились с ним по низкой рождаемости.</div>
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
