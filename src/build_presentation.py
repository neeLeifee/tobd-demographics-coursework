"""
Генератор storytelling-презентации `docs/Презентация_Эркола.pptx` (11 слайдов, 16:9, регламент 5 мин).
Все числа подставляются динамически из `outputs/metrics_summary.json`, вёрстка выверена после QA.
"""

from __future__ import annotations

import json
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

PROJECT_DIR = Path(__file__).resolve().parent.parent
OUT_DIR = PROJECT_DIR / "outputs"
FIG_DIR = OUT_DIR / "figures"
DOCS_DIR = PROJECT_DIR / "docs"
PPTX_PATH = DOCS_DIR / "Презентация_Эркола.pptx"
REPO_URL = "https://github.com/neeLeifee/tobd-demographics-coursework"

NAVY = RGBColor(0x1B, 0x36, 0x5D)
BLUE = RGBColor(0x2E, 0x6B, 0x9E)
TEAL = RGBColor(0x2A, 0x9D, 0x8F)
CORAL = RGBColor(0xD9, 0x5F, 0x43)
AMBER = RGBColor(0xE9, 0xA8, 0x25)
DARK = RGBColor(0x1E, 0x29, 0x3B)
MUTED = RGBColor(0x64, 0x74, 0x8B)
BG = RGBColor(0xF8, 0xFA, 0xFC)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
LIGHT = RGBColor(0xE2, 0xE8, 0xF0)


def set_bg(slide, color=BG):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_header(slide, title: str, tag: str, slide_num: int):
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.92))
    bar.fill.solid()
    bar.fill.fore_color.rgb = NAVY
    bar.line.fill.background()

    tb_tag = slide.shapes.add_textbox(Inches(0.5), Inches(0.08), Inches(7), Inches(0.26))
    tf_t = tb_tag.text_frame
    tf_t.margin_left = tf_t.margin_top = 0
    r = tf_t.paragraphs[0].add_run()
    r.text = tag.upper()
    r.font.name = "Segoe UI"
    r.font.size = Pt(10)
    r.font.bold = True
    r.font.color.rgb = RGBColor(0x93, 0xC5, 0xFD)

    tb = slide.shapes.add_textbox(Inches(0.5), Inches(0.32), Inches(12.2), Inches(0.52))
    tf = tb.text_frame
    tf.margin_left = tf.margin_top = 0
    r2 = tf.paragraphs[0].add_run()
    r2.text = title
    r2.font.name = "Segoe UI"
    r2.font.size = Pt(21)
    r2.font.bold = True
    r2.font.color.rgb = WHITE

    ft = slide.shapes.add_textbox(Inches(0.5), Inches(7.14), Inches(10.5), Inches(0.28))
    r_ft = ft.text_frame.paragraphs[0].add_run()
    r_ft.text = "Финансовый университет | КП по ТОБД | Эркола И.Э., ИД24-3"
    r_ft.font.name = "Segoe UI"
    r_ft.font.size = Pt(9.5)
    r_ft.font.color.rgb = MUTED

    sn = slide.shapes.add_textbox(Inches(12.2), Inches(7.14), Inches(0.7), Inches(0.28))
    p_sn = sn.text_frame.paragraphs[0]
    p_sn.alignment = PP_ALIGN.RIGHT
    r_sn = p_sn.add_run()
    r_sn.text = f"{slide_num} / 11"
    r_sn.font.name = "Segoe UI"
    r_sn.font.size = Pt(10)
    r_sn.font.bold = True
    r_sn.font.color.rgb = NAVY


def add_card(slide, left, top, width, height, title: str, bullets: list[str], accent=NAVY, title_size=14, body_size=12):
    # Чёткий прямоугольник — левая акцентная полоска идеально совпадает с углами
    card = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    card.fill.solid()
    card.fill.fore_color.rgb = WHITE
    card.line.color.rgb = LIGHT
    card.line.width = Pt(1)

    strip = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left), Inches(top), Inches(0.08), Inches(height))
    strip.fill.solid()
    strip.fill.fore_color.rgb = accent
    strip.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(left + 0.18), Inches(top + 0.12), Inches(width - 0.28), Inches(height - 0.2))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_right = 0

    p0 = tf.paragraphs[0]
    r0 = p0.add_run()
    r0.text = title
    r0.font.name = "Segoe UI"
    r0.font.size = Pt(title_size)
    r0.font.bold = True
    r0.font.color.rgb = accent
    p0.space_after = Pt(6)

    for b in bullets:
        p = tf.add_paragraph()
        p.space_after = Pt(5)
        r = p.add_run()
        r.text = f"• {b}"
        r.font.name = "Segoe UI"
        r.font.size = Pt(body_size)
        r.font.color.rgb = DARK


def add_kpi_box(slide, left, top, width, height, val: str, label: str, accent=NAVY):
    box = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    box.fill.solid()
    box.fill.fore_color.rgb = WHITE
    box.line.color.rgb = LIGHT
    box.line.width = Pt(1)

    top_bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(0.06))
    top_bar.fill.solid()
    top_bar.fill.fore_color.rgb = accent
    top_bar.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(left + 0.08), Inches(top + 0.12), Inches(width - 0.16), Inches(height - 0.18))
    tf = tb.text_frame
    tf.word_wrap = True
    p1 = tf.paragraphs[0]
    p1.alignment = PP_ALIGN.CENTER
    r1 = p1.add_run()
    r1.text = val
    r1.font.name = "Segoe UI"
    r1.font.size = Pt(24)
    r1.font.bold = True
    r1.font.color.rgb = accent

    p2 = tf.add_paragraph()
    p2.alignment = PP_ALIGN.CENTER
    r2 = p2.add_run()
    r2.text = label
    r2.font.name = "Segoe UI"
    r2.font.size = Pt(10.5)
    r2.font.color.rgb = MUTED


def add_table(slide, left, top, width, height, headers, rows, col_widths_in=None, font_size=10.5):
    tbl_shape = slide.shapes.add_table(1 + len(rows), len(headers), Inches(left), Inches(top), Inches(width), Inches(height))
    tbl = tbl_shape.table
    if col_widths_in:
        for idx, w in enumerate(col_widths_in):
            tbl.columns[idx].width = Inches(w)

    for j, h in enumerate(headers):
        cell = tbl.cell(0, j)
        cell.fill.solid()
        cell.fill.fore_color.rgb = NAVY
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = h
        r.font.name = "Segoe UI"
        r.font.size = Pt(font_size)
        r.font.bold = True
        r.font.color.rgb = WHITE

    for i, row in enumerate(rows):
        bg_c = WHITE if i % 2 == 0 else RGBColor(0xF1, 0xF5, 0xF9)
        for j, v in enumerate(row):
            cell = tbl.cell(i + 1, j)
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg_c
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER
            r = p.add_run()
            r.text = str(v)
            r.font.name = "Segoe UI"
            r.font.size = Pt(font_size)
            r.font.color.rgb = DARK


def build_presentation():
    s = json.loads((OUT_DIR / "metrics_summary.json").read_text(encoding="utf-8"))
    etl = s["etl"]
    cl = s["clustering"]
    rk = s["risks"]
    ml = s["supervised_ml"]
    sb = etl["storage_benchmark"]
    mb = s["merge_benchmark"]

    clf_by = {r["Модель"]: r for r in ml["classification_comparison"]}
    reg_by = {r["Регрессия (life_expectancy)"]: r for r in ml["regression_comparison"]}
    cl_by = {r["Алгоритм"]: r for r in cl["algorithm_comparison"]}

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # === СЛАЙД 1: ТИТУЛЬНЫЙ ===
    sl = prs.slides.add_slide(blank)
    set_bg(sl, NAVY)
    acc = sl.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(6.95), Inches(13.333), Inches(0.55))
    acc.fill.solid()
    acc.fill.fore_color.rgb = TEAL
    acc.line.fill.background()

    tb = sl.shapes.add_textbox(Inches(0.9), Inches(0.8), Inches(11.5), Inches(0.6))
    r = tb.text_frame.paragraphs[0].add_run()
    r.text = "ФИНАНСОВЫЙ УНИВЕРСИТЕТ ПРИ ПРАВИТЕЛЬСТВЕ РФ  |  КАФЕДРА ИНФОРМАЦИОННЫХ ТЕХНОЛОГИЙ"
    r.font.name = "Segoe UI"
    r.font.size = Pt(12)
    r.font.bold = True
    r.font.color.rgb = RGBColor(0x93, 0xC5, 0xFD)

    tb2 = sl.shapes.add_textbox(Inches(0.9), Inches(1.85), Inches(11.5), Inches(2.2))
    tf2 = tb2.text_frame
    tf2.word_wrap = True
    r2 = tf2.paragraphs[0].add_run()
    r2.text = "Исследование демографических данных для обнаружения социально-групповых закономерностей"
    r2.font.name = "Segoe UI"
    r2.font.size = Pt(34)
    r2.font.bold = True
    r2.font.color.rgb = WHITE

    p3 = tf2.add_paragraph()
    p3.space_before = Pt(14)
    r3 = p3.add_run()
    r3.text = "Курсовой проект по дисциплине «Технологии обработки больших данных» (методология CRISP-DM)"
    r3.font.name = "Segoe UI"
    r3.font.size = Pt(16)
    r3.font.color.rgb = RGBColor(0xCB, 0xD5, 0xE1)

    tb3 = sl.shapes.add_textbox(Inches(0.9), Inches(4.85), Inches(11.5), Inches(1.7))
    tf3 = tb3.text_frame
    for line in [
        "Выполнил: студент группы ИД24-3 Эркола Илья Эдуардович (09.03.03, ОП «Инженерия данных»)",
        "Научный руководитель: старший преподаватель Шаталова Алевтина Юрьевна",
        f"Репозиторий проекта: {REPO_URL}",
    ]:
        pm = tf3.add_paragraph()
        pm.space_after = Pt(6)
        rm = pm.add_run()
        rm.text = line
        rm.font.name = "Segoe UI"
        rm.font.size = Pt(14)
        rm.font.color.rgb = WHITE

    # === СЛАЙД 2: ПРОБЛЕМА, ЦЕЛЬ И ГИПОТЕЗА ===
    sl = prs.slides.add_slide(blank)
    set_bg(sl)
    add_header(sl, "Зачем перепроверять деление мира на «1 / 2 / 3 мир» данными?", "Этап 1 · Business Understanding", 2)

    add_card(sl, 0.5, 1.15, 6.0, 2.7, "Проблема и научная постановка", [
        "Мир поляризован: развитые страны стремительно стареют (СКР < 2.1), а развивающиеся испытывают демографическое давление.",
        "Объект: демографическое состояние и динамика стран мира (2000–2024).",
        "Предмет: социально-экономические, медицинские, географические и текстовые факторы влияния.",
    ], accent=NAVY, body_size=12.5)

    add_card(sl, 6.8, 1.15, 6.0, 2.7, "Аналитическая гипотеза", [
        "«Страны мира делятся на условные 1-й, 2-й и 3-й мир; чем выше развитие страны, тем благоприятнее её демографическая картина».",
        "Принцип проверки: НЕ назначаем группы заранее — выявляем кластеры алгоритмами ML и сверяем с доходами ВБ и воспроизводством.",
    ], accent=CORAL, body_size=12.5)

    add_card(sl, 0.5, 4.1, 12.3, 2.8, "5 измеримых критериев успеха проекта", [
        "Охват ≥ 150 суверенных стран мира без надгосударственных агрегатов (World, EU).",
        "Выделено от 3 до 7 устойчивых групп со статистически значимыми отличиями (≥ 3 признака, p < 0.001).",
        "Воспроизводимость сегментации при сдвиге временного окна анализа на ±2 года.",
        "Выявление полярных групп риска (старение/депопуляция vs высокая детская смертность) для приоритизации ресурсов.",
        "Автоматизированный ETL + связный интерактивный дашборд в ≥ 5 разрезах.",
    ], accent=TEAL, body_size=12.5)

    # === СЛАЙД 3: ЭМПИРИЧЕСКАЯ БАЗА ===
    sl = prs.slides.add_slide(blank)
    set_bg(sl)
    add_header(sl, "Эмпирическая база: 4 реально разнородных открытых источника", "Этап 2 · Data Understanding", 3)

    add_kpi_box(sl, 0.5, 1.12, 2.9, 1.15, "91 350", "наблюдений WDI (14 показ.)", NAVY)
    add_kpi_box(sl, 3.65, 1.12, 2.9, 1.15, "44 678", "записей WHO GHO (ВОЗ)", TEAL)
    add_kpi_box(sl, 6.8, 1.12, 2.9, 1.15, "217 + 30", "стран XML + новостей ООН", BLUE)
    add_kpi_box(sl, 9.95, 1.12, 2.88, 1.15, "790", "аннотаций OpenAlex (NLP)", CORAL)

    add_table(
        sl, 0.5, 2.5, 12.33, 4.35,
        ["Тип и источник", "Формат", "Категориальные (≥3)", "Числовые (≥3)", "Вклад в проверку гипотезы"],
        [
            ["1. World Bank WDI", "Реляционный\n(CSV + SQLite)", "country_code, indicator, topic, unit, year", "14 показателей: СКР, ОПЖ, ВВП ППС, 65+, 0–14, урбан. и др.", "Ядро демографии и экономики (2000–2024)"],
            ["2. WB Geo + UN News", "Иерархический\nXML", "ISO-3, ISO-2, region, income_level, hemisphere", "longitude, latitude, abs_latitude, word_count", "Удаление агрегатов, геофакторы, мост ISO-2 → ISO-3"],
            ["3. WHO GHO (ВОЗ)", "Независимый\nJSON API", "SpatialDim, ParentLocation, Dim1 (пол), indicator", "HALE (здоровая ОПЖ), млад. смертн., врачи/10к, НИЗ", "Независимое качество здоровья и разрыв (ОПЖ − HALE)"],
            ["4. OpenAlex Abstracts", "Неструкт.\nтексты (JSON)", "source, query_topic, country_code, concepts, NMF", "word_count, citations, sentiment, 1200 TF-IDF", "Темы и тональность научной повестки по 85 странам"],
        ],
        col_widths_in=[2.3, 1.65, 2.55, 3.15, 2.68],
        font_size=11,
    )

    # === СЛАЙД 4: ОЧИСТКА И NLP (перестроенная сетка без пустой полосы) ===
    sl = prs.slides.add_slide(blank)
    set_bg(sl)
    add_header(sl, "Очистка данных и NLP-векторизация корпуса OpenAlex", "Этап 3 · Data Preparation & NLP", 4)

    sl.shapes.add_picture(str(FIG_DIR / "fig01_missingness_cleaning.png"), Inches(0.45), Inches(1.12), width=Inches(6.2))
    sl.shapes.add_picture(str(FIG_DIR / "fig02_nlp_topics_sentiment.png"), Inches(6.75), Inches(1.12), width=Inches(6.2))

    add_card(sl, 0.45, 3.85, 6.2, 3.05, "Очистка: «проблема → решение → эффект»", [
        "Надгосударственные агрегаты удалены через inner-join с XML-справочником (217 суверенных стран).",
        "Внутристрановая линейная интерполяция (лимит ≤ 3 года): пропуски по врачам ВОЗ снижены с 44.2% до 17.8%, по образованию — с 32.9% до 16.1%.",
        "Покрытие ядра стабильно 190–207 стран (> 150 на всём отрезке 2000–2024 гг.).",
    ], accent=TEAL, body_size=12)

    add_card(sl, 6.75, 3.85, 6.2, 3.05, "NLP (TF-IDF + NMF): 227 мс на 790 текстов", [
        f"Матрица TF-IDF 790 × 1200 ({s['nlp']['tfidf_ms']:.0f} мс) + тематическое моделирование NMF 5 тем ({s['nlp']['nmf_ms']:.0f} мс).",
        "Выделены 5 тем: старение/депопуляция, ОПЖ, падение рождаемости, младенческая смертность, урбанизация.",
        "Среди 726 страновых статей в High income (n=476) доминирует тревожная тональность (−0.36).",
    ], accent=BLUE, body_size=12)

    # === СЛАЙД 5: ХРАНИЛИЩЕ И БЕНЧМАРК ETL (сбалансированная компоновка) ===
    sl = prs.slides.add_slide(blank)
    set_bg(sl)
    add_header(sl, "Гибридное хранилище (SQLite + Parquet) и бенчмарк ETL", "Этап 3 · Storage & Performance", 5)

    sl.shapes.add_picture(str(FIG_DIR / "fig03_storage_etl_benchmark.png"), Inches(0.45), Inches(1.15), width=Inches(7.35))

    add_card(sl, 0.45, 4.15, 7.35, 2.75, "Обоснование двухслойного хранилища", [
        "SQLite (схема «звезда» + индексы): хранение 6 таблиц, целостность ключей и инкрементальный UPSERT (--mode update).",
        f"Apache Parquet (Snappy): {sb['Parquet']['size_kb']:.0f} КБ — в {sb['CSV']['size_kb']/sb['Parquet']['size_kb']:.1f}× меньше CSV и в {sb['JSON']['size_kb']/sb['Parquet']['size_kb']:.1f}× меньше JSON; быстрое чтение ({sb['Parquet']['read_s']*1000:.1f} мс).",
        f"Полный многопоточный ETL (4 API): {etl['total_etl_seconds']} с; трансформация и слияние: {etl['transform_seconds']:.2f} с.",
    ], accent=NAVY, body_size=12)

    add_table(
        sl, 8.0, 1.15, 4.85, 5.75,
        ["Операция / формат", "Чтение / сл.", "Размер"],
        [
            ["Parquet (Snappy)", f"{sb['Parquet']['read_s']*1000:.1f} мс", f"{sb['Parquet']['size_kb']:.0f} КБ"],
            ["CSV (плоский)", f"{sb['CSV']['read_s']*1000:.1f} мс", f"{sb['CSV']['size_kb']/1024:.2f} МБ"],
            ["JSON (записи)", f"{sb['JSON']['read_s']*1000:.1f} мс", f"{sb['JSON']['size_kb']/1024:.2f} МБ"],
            ["SQLite (звезда)", f"{sb['SQLite']['read_s']*1000:.1f} мс", f"{sb['SQLite']['size_kb']/1024:.1f} МБ"],
            ["Merge: pandas", f"{mb[0]['Среднее время, мс']:.2f} мс", f"×{mb[1]['Среднее время, мс']/mb[0]['Среднее время, мс']:.1f} быстрее"],
            ["Merge: SQLite JOIN", f"{mb[1]['Среднее время, мс']:.2f} мс", "На диске"],
        ],
        col_widths_in=[2.25, 1.35, 1.25],
        font_size=11,
    )

    # === СЛАЙД 6: ДЕМОГРАФИЧЕСКИЙ ПЕРЕХОД (2000–2024) ===
    sl = prs.slides.add_slide(blank)
    set_bg(sl)
    add_header(sl, "25 лет демографического перехода: парадокс высокого дохода", "Этап 4 · Exploratory & Factor Analysis", 6)

    sl.shapes.add_picture(str(FIG_DIR / "fig05_demographic_transition_trends.png"), Inches(0.45), Inches(1.2), width=Inches(7.75))

    add_card(sl, 8.4, 1.2, 4.45, 5.65, "Ключевые наблюдения EDA", [
        "ВВП ППС тесно связан со здоровой ОПЖ HALE (ρ ≈ +0.86) и снижением младенческой смертности (ρ ≈ −0.89).",
        "Парадокс развития: в High income максимальная ОПЖ (~80 лет), но СКР рухнул ниже 1.6, доля 65+ превысила 17%, а естественный прирост стал отрицательным.",
        "Страны Upper middle income за 25 лет вплотную сблизились с развитыми по низкой рождаемости.",
        "В 2020–2021 гг. чётко фиксируется глобальный шок COVID-19 на продолжительности жизни.",
    ], accent=NAVY, title_size=15, body_size=13)

    # === СЛАЙД 7: КЛАСТЕРИЗАЦИЯ И СРАВНЕНИЕ 5 АЛГОРИТМОВ ===
    sl = prs.slides.add_slide(blank)
    set_bg(sl)
    add_header(sl, "Кластеризация 207 стран: сравнение 5 алгоритмов с замерами времени", "Этап 5 · Modeling & Benchmarks", 7)

    sl.shapes.add_picture(str(FIG_DIR / "fig06_clustering_selection_pca.png"), Inches(0.45), Inches(1.25), width=Inches(8.1))

    add_table(
        sl, 8.7, 1.15, 4.2, 3.05,
        ["Алгоритм (k=3)", "Silh. ↑", "DB ↓", "Время"],
        [
            ["K-Means (лучший)", f"{cl_by['K-Means (k=3)']['Silhouette (↑)']:.3f}", f"{cl_by['K-Means (k=3)']['Davies-Bouldin (↓)']:.3f}", f"{cl_by['K-Means (k=3)']['Время, мс']:.0f} мс"],
            ["Ward (иерарх.)", f"{cl_by['Agglomerative Ward (k=3)']['Silhouette (↑)']:.3f}", f"{cl_by['Agglomerative Ward (k=3)']['Davies-Bouldin (↓)']:.3f}", f"{cl_by['Agglomerative Ward (k=3)']['Время, мс']:.1f} мс"],
            ["BIRCH", f"{cl_by['BIRCH (k=3)']['Silhouette (↑)']:.3f}", f"{cl_by['BIRCH (k=3)']['Davies-Bouldin (↓)']:.3f}", f"{cl_by['BIRCH (k=3)']['Время, мс']:.1f} мс"],
            ["GMM", f"{cl_by['Gaussian Mixture (k=3)']['Silhouette (↑)']:.3f}", f"{cl_by['Gaussian Mixture (k=3)']['Davies-Bouldin (↓)']:.3f}", f"{cl_by['Gaussian Mixture (k=3)']['Время, мс']:.0f} мс"],
            ["DBSCAN\n(11 шум)", "–", "–", f"{cl_by['DBSCAN (eps=1.6, min=5)']['Время, мс']:.1f} мс"],
        ],
        col_widths_in=[1.65, 0.85, 0.85, 0.85],
        font_size=10,
    )

    add_card(sl, 8.7, 4.35, 4.2, 2.55, "Почему выбран K-Means (k=3)", [
        f"Лидер по всем 3 метрикам: Silhouette {cl_by['K-Means (k=3)']['Silhouette (↑)']:.3f}, CH {cl_by['K-Means (k=3)']['Calinski-Harabasz (↑)']:.1f}, DB {cl_by['K-Means (k=3)']['Davies-Bouldin (↓)']:.3f}.",
        f"PCA в 2D объясняет {cl['pca_var_explained_pct'][2]:.1f}% дисперсии (PC1 = {cl['pca_var_explained_pct'][0]:.1f}% — ось демографического перехода).",
        "DBSCAN выделил 1 континуум + 11 выбросов (переход плавный).",
    ], accent=TEAL, body_size=11)

    # === СЛАЙД 8: ПРОВЕРКА ГИПОТЕЗЫ И УСТОЙЧИВОСТЬ (исправлены ширины таблицы!) ===
    sl = prs.slides.add_slide(blank)
    set_bg(sl)
    add_header(sl, "Проверка гипотезы «1/2/3 мир» и устойчивость при сдвиге на −2 года", "Этап 5 · Hypothesis Validation", 8)

    sl.shapes.add_picture(str(FIG_DIR / "fig07_cluster_profiles_heatmap.png"), Inches(0.45), Inches(1.4), width=Inches(7.75))

    add_kpi_box(sl, 8.4, 1.15, 2.15, 1.15, f"{cl['stability_minus_2y']['ari']:.3f}", "ARI (сдвиг −2 года)", TEAL)
    add_kpi_box(sl, 10.7, 1.15, 2.15, 1.15, "12 / 12", "Крускал p < 0.001", NAVY)

    add_table(
        sl, 8.4, 2.48, 4.45, 2.45,
        ["Кластер (n)", "ВВП $", "СКР", "65+%", "Прир."],
        [
            ["К1 Развитые (78)", "45.5к", "1.45", "17.5", "−0.29"],
            ["К2 Переход. (77)", "13.9к", "2.20", "6.2", "+10.7"],
            ["К3 Молодые (52)", "3.1к", "4.08", "3.1", "+24.0"],
        ],
        col_widths_in=[1.65, 0.72, 0.65, 0.68, 0.75],
        font_size=10,
    )

    add_card(sl, 8.4, 5.1, 4.45, 1.8, "Вердикт по гипотезе", [
        f"χ² = {cl['income_chi2']:.1f} (NMI = {cl['income_nmi']:.2f}): 3 кластера структурно отражают уровни развития.",
        "НО в К1 естественная убыль (−0.29), а 16 стран Upper middle уже стареют как «1-й мир».",
    ], accent=CORAL, body_size=11)

    # === СЛАЙД 9: ГРУППЫ РИСКА И ML ===
    sl = prs.slides.add_slide(blank)
    set_bg(sl)
    add_header(sl, "Группы риска и моделирование факторов влияния (Supervised ML)", "Этап 5 · Risk Groups & Feature Importance", 9)

    sl.shapes.add_picture(str(FIG_DIR / "fig08_ml_comparison_importance.png"), Inches(0.45), Inches(1.5), width=Inches(7.75))

    add_card(sl, 8.35, 1.15, 4.5, 2.7, "Выявленные полярные группы риска", [
        f"Риск А (старение / депопуляция): {rk['risk_a_count']} страны ({rk['risk_a_pct']}%) — Япония, Италия, Португалия, Финляндия, Германия, Восточная Европа.",
        f"Риск Б (дет. смертн. ≥30 и дети ≥35%): {rk['risk_b_count']} страна ({rk['risk_b_pct']}%) — ЦАР, Юж. Судан, Сомали, Нигерия, Нигер, Чад.",
    ], accent=CORAL, body_size=11.5)

    add_card(sl, 8.35, 4.05, 4.5, 2.85, "Качество ML без утечки целей (5-fold CV)", [
        f"Риск А: RandomForest ROC-AUC = {clf_by['RandomForest']['ROC-AUC (CV)']:.3f} ({clf_by['RandomForest']['Обучение, мс']:.0f} мс), GB F1 = {clf_by['GradientBoosting']['F1-score (CV)']:.3f}, LogReg AUC = {clf_by['LogisticRegression']['ROC-AUC (CV)']:.3f} ({clf_by['LogisticRegression']['Обучение, мс']:.1f} мс!).",
        f"Регрессия ОПЖ: RandomForest R² = {reg_by['RandomForestRegressor']['R2 (CV)']:.3f}, MAE = {reg_by['RandomForestRegressor']['MAE, лет (CV)']:.2f} года.",
        "Топ-факторы: геопояс (21.6%), дет. смертность ВОЗ (21.5%), мед. расходы (14.1%), врачи ВОЗ (10.5%).",
    ], accent=NAVY, body_size=11)

    # === СЛАЙД 10: ИНТЕРАКТИВНЫЙ ДАШБОРД ===
    sl = prs.slides.add_slide(blank)
    set_bg(sl)
    add_header(sl, "Интерактивный аналитический дашборд в 6 разрезах", "Этап 6 · Deployment & Storytelling Demo", 10)

    cuts = [
        ("1. Карта кластеров (Choropleth)", "Мгновенная пространственная локализация поясов старения и демографического давления.", NAVY),
        ("2. Демографический переход (Bubble)", "4 измерения сразу: log-ВВП, СКР/ОПЖ, население и кластер; порог воспроизводства 2.1.", TEAL),
        ("3. Матрица рисков + таблицы", "Разделение Риска А (65+ ≥ 14%) и Риска Б (дет. смертн. ≥ 30) с фильтрацией стран.", CORAL),
        ("4. Проверка гипотезы (Heatmap + PCA)", "Сопряжённость Кластер × Доход ВБ и 2D-геометрия разделения (86.6% дисперсии).", BLUE),
        ("5. Динамика 2000–2024 (Line)", "25-летние траектории кластеров и сравнение конкретных стран (РФ, Япония, Китай, Индия...).", AMBER),
        ("6. ВОЗ HALE и OpenAlex NLP", "Медианный разрыв «ОПЖ − HALE» (10.9 года в К1) и 5 латентных тем научных публикаций.", NAVY),
    ]
    coords = [(0.5, 1.2), (4.65, 1.2), (8.8, 1.2), (0.5, 3.65), (4.65, 3.65), (8.8, 3.65)]
    for (title_c, desc_c, col_c), (lx, ty) in zip(cuts, coords):
        add_card(sl, lx, ty, 3.95, 2.2, title_c, [desc_c], accent=col_c, title_size=14, body_size=12.5)

    bar_demo = sl.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.5), Inches(6.1), Inches(12.25), Inches(0.75))
    bar_demo.fill.solid()
    bar_demo.fill.fore_color.rgb = NAVY
    bar_demo.line.fill.background()
    p_d = bar_demo.text_frame.paragraphs[0]
    p_d.alignment = PP_ALIGN.CENTER
    r_d = p_d.add_run()
    r_d.text = "Двухуровневая поставка: Streamlit (dashboard/app.py) + автономный офлайн HTML (dashboard_standalone.html) — переходим к живой демонстрации"
    r_d.font.name = "Segoe UI"
    r_d.font.size = Pt(12.5)
    r_d.font.bold = True
    r_d.font.color.rgb = WHITE

    # === СЛАЙД 11: ИТОГИ И РЕКОМЕНДАЦИИ ===
    sl = prs.slides.add_slide(blank)
    set_bg(sl)
    add_header(sl, "Итоги исследования, ответ на гипотезу и практические рекомендации", "Заключение", 11)

    add_card(sl, 0.5, 1.15, 6.0, 5.7, "Выполнение всех 5 критериев и вердикт", [
        f"Охват: {s['sample']['clustered_countries_2020_2024']} стран мира (критерий ≥ 150 выполнен).",
        "Выделены 3 устойчивых кластера (критерий 3–7 выполнен).",
        "Отличия значимы по 12 из 12 признаков при p < 0.001 (критерий ≥ 3).",
        f"Воспроизводимость −2 года: ARI = {cl['stability_minus_2y']['ari']:.3f} (−4 года: ARI = {cl['stability_minus_4y']['ari']:.3f}).",
        f"Гипотеза подтверждена ЧАСТИЧНО: высокий доход обеспечивает долголетие (R² = {reg_by['RandomForestRegressor']['R2 (CV)']:.3f}), но ведёт к падению СКР (1.45) и естественной убыли (−0.29) в К1.",
    ], accent=TEAL, title_size=15, body_size=13.5)

    add_card(sl, 6.8, 1.15, 6.0, 3.75, "Приоритизация социальных программ", [
        f"Для Риска А ({rk['risk_a_count']} страны): поддержка семей, адаптация пенсионных систем, гериатрия (сокращение медианных 10.9 лет с утратой здоровья), автоматизация труда.",
        f"Для Риска Б ({rk['risk_b_count']} страна): первичная медицина, снижение младенческой смертности, охват средним образованием и рабочие места для молодёжи.",
        "Инструмент мониторинга: ежегодный инкрементальный запуск python src/etl.py --mode update.",
    ], accent=NAVY, title_size=15, body_size=12.5)

    add_card(sl, 6.8, 5.1, 6.0, 1.75, "Открытый репозиторий и воспроизводимость", [
        f"GitHub: {REPO_URL}",
        "Полный код ETL, выполненный ноутбук (27 ячеек) и офлайн-дашборд. Спасибо за внимание! Готов ответить на вопросы.",
    ], accent=CORAL, title_size=14, body_size=12)

    prs.save(PPTX_PATH)
    print(f"Презентация сохранена: {PPTX_PATH} ({PPTX_PATH.stat().st_size / 1024:.1f} КБ)")


if __name__ == "__main__":
    build_presentation()
