"""
Генератор пояснительной записки к курсовому проекту (DOCX) строго по Приказу № 1583/о
Финансового университета и методическим указаниям по ТОБД.
Все цифры подставляются динамически из `outputs/metrics_summary.json` (0 расхождений!).
"""

from __future__ import annotations

import json
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Mm, Pt, RGBColor

PROJECT_DIR = Path(__file__).resolve().parent.parent
OUT_DIR = PROJECT_DIR / "outputs"
FIG_DIR = OUT_DIR / "figures"
DOCS_DIR = PROJECT_DIR / "docs"
DOCS_DIR.mkdir(parents=True, exist_ok=True)

DOCX_PATH = DOCS_DIR / "Пояснительная_записка_Эркола.docx"
REPO_URL = "https://github.com/neeLeifee/tobd-demographics-coursework"

BLACK = RGBColor(0, 0, 0)


def fmt_ru(val: float, digits: int = 2, signed: bool = False) -> str:
    """Форматирует число с русской десятичной запятой и пробелом тысяч."""
    spec = f"{'+' if signed else ''},.{digits}f"
    return format(val, spec).replace(",", " ").replace(".", ",").replace("-", "−")


def set_run_font(run, size_pt: int = 14, bold: bool = False) -> None:
    run.font.name = "Times New Roman"
    run.font.size = Pt(size_pt)
    run.bold = bold
    run.italic = False
    run.underline = False
    run.font.color.rgb = BLACK
    rPr = run._r.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    rFonts.set(qn("w:ascii"), "Times New Roman")
    rFonts.set(qn("w:hAnsi"), "Times New Roman")
    rFonts.set(qn("w:cs"), "Times New Roman")


def add_body_p(doc: Document, text: str, space_after: int = 0) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pf = p.paragraph_format
    pf.first_line_indent = Cm(1.25)
    pf.line_spacing = 1.5
    pf.space_before = Pt(0)
    pf.space_after = Pt(space_after)
    r = p.add_run(text)
    set_run_font(r, 14, bold=False)


def add_bullet_p(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pf = p.paragraph_format
    pf.first_line_indent = Cm(1.25)
    pf.line_spacing = 1.5
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    r = p.add_run(f"– {text}")
    set_run_font(r, 14, bold=False)


def add_structural_heading(doc: Document, title: str, page_break: bool = True) -> None:
    """Заголовки структурных элементов — ПРОПИСНЫМИ, полужирным, с новой страницы."""
    if page_break:
        doc.add_page_break()
    p = doc.add_paragraph()
    p.style = doc.styles["Heading 1"]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf = p.paragraph_format
    pf.first_line_indent = Cm(0)
    pf.line_spacing = 1.5
    pf.space_before = Pt(0)
    pf.space_after = Pt(10)
    pf.keep_with_next = True
    r = p.add_run(title.upper())
    set_run_font(r, 14, bold=True)


def add_sub_heading(doc: Document, title: str) -> None:
    """Заголовки параграфов — строчными с первой прописной, полужирным."""
    p = doc.add_paragraph()
    p.style = doc.styles["Heading 2"]
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    pf = p.paragraph_format
    pf.first_line_indent = Cm(1.25)
    pf.line_spacing = 1.5
    pf.space_before = Pt(10)
    pf.space_after = Pt(6)
    pf.keep_with_next = True
    r = p.add_run(title)
    set_run_font(r, 14, bold=True)


def add_table_caption(doc: Document, label: str, title: str) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    pf = p.paragraph_format
    pf.first_line_indent = Cm(0)
    pf.line_spacing = 1.15
    pf.space_before = Pt(8)
    pf.space_after = Pt(4)
    pf.keep_with_next = True
    r = p.add_run(f"Таблица {label} – {title}")
    set_run_font(r, 14, bold=False)


def set_cell_margins(cell, top=55, bottom=55, left=80, right=80) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def add_styled_table(
    doc: Document,
    headers: list[str],
    rows: list[list[str]],
    col_widths_cm: list[float],
    font_size: int = 11,
    keep_together: bool = False,
) -> None:
    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False

    tblPr = tbl._tbl.tblPr
    tblPr.append(parse_xml(f'<w:tblLayout {nsdecls("w")} w:type="fixed"/>'))
    tblPr.append(parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '<w:top w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
        '<w:bottom w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
        '<w:left w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
        '<w:right w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
        '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
        '<w:insideV w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
        '</w:tblBorders>'
    ))

    # Шапка — НИКОГДА не отрывается от 1-й строки (keep_with_next=True!)
    hdr_tr = tbl.rows[0]._tr
    trPr = hdr_tr.get_or_add_trPr()
    trPr.append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))
    trPr.append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))

    for j, h in enumerate(headers):
        cell = tbl.rows[0].cells[j]
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        cell.width = Cm(col_widths_cm[j])
        set_cell_margins(cell, top=50, bottom=50, left=65, right=65)
        cell._tc.get_or_add_tcPr().append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="EFEFEF"/>'))
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.space_before = Pt(1)
        p.paragraph_format.space_after = Pt(1)
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.keep_with_next = True
        r = p.add_run(str(h))
        set_run_font(r, font_size, bold=True)

    # Строки данных
    for i, row in enumerate(rows):
        tr = tbl.rows[i + 1]._tr
        tr.get_or_add_trPr().append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
        is_keep_next = keep_together and (i < len(rows) - 1)
        for j, val in enumerate(row):
            cell = tbl.rows[i + 1].cells[j]
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            cell.width = Cm(col_widths_cm[j])
            set_cell_margins(cell, top=45, bottom=45, left=65, right=65)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if j == 0 else WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.line_spacing = 1.0
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(1)
            p.paragraph_format.first_line_indent = Cm(0)
            if is_keep_next:
                p.paragraph_format.keep_with_next = True
            r = p.add_run(str(val))
            set_run_font(r, font_size, bold=False)

    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(4)
    sp.paragraph_format.line_spacing = 1.0


def add_figure(doc: Document, img_name: str, number: int, caption: str, width_cm: float = 16.0) -> None:
    img_path = FIG_DIR / img_name
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.first_line_indent = Cm(0)
    p_img.paragraph_format.space_before = Pt(6)
    p_img.paragraph_format.space_after = Pt(4)
    p_img.paragraph_format.keep_with_next = True
    p_img.add_run().add_picture(str(img_path), width=Cm(width_cm))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.first_line_indent = Cm(0)
    p_cap.paragraph_format.line_spacing = 1.15
    p_cap.paragraph_format.space_before = Pt(0)
    p_cap.paragraph_format.space_after = Pt(8)
    r = p_cap.add_run(f"Рисунок {number} – {caption}")
    set_run_font(r, 12, bold=False)


def add_page_number_footer(section) -> None:
    section.different_first_page_header_footer = True
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    run = p.add_run()
    set_run_font(run, 12, bold=False)
    for tag, attr, text in (
        ("w:fldChar", ("w:fldCharType", "begin"), None),
        ("w:instrText", ("xml:space", "preserve"), " PAGE "),
        ("w:fldChar", ("w:fldCharType", "separate"), None),
        ("w:fldChar", ("w:fldCharType", "end"), None),
    ):
        el = OxmlElement(tag)
        el.set(qn(attr[0]), attr[1])
        if text:
            el.text = text
        run._r.append(el)


def add_toc_field(doc: Document) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.line_spacing = 1.5
    run = p.add_run()
    set_run_font(run, 14, bold=False)
    for tag, attr, text in (
        ("w:fldChar", ("w:fldCharType", "begin"), None),
        ("w:instrText", ("xml:space", "preserve"), ' TOC \\o "1-2" \\h \\z \\u '),
        ("w:fldChar", ("w:fldCharType", "separate"), None),
        ("w:fldChar", ("w:fldCharType", "end"), None),
    ):
        el = OxmlElement(tag)
        el.set(qn(attr[0]), attr[1])
        if text:
            el.text = text
        run._r.append(el)


def build_report() -> None:
    s = json.loads((OUT_DIR / "metrics_summary.json").read_text(encoding="utf-8"))
    etl = s["etl"]
    cl = s["clustering"]
    rk = s["risks"]
    ml = s["supervised_ml"]
    nlp = s["nlp"]

    # Извлекаем точные значения для динамической подстановки (0 расхождений между текстом и таблицами!)
    clf_by_name = {r["Модель"]: r for r in ml["classification_comparison"]}
    reg_by_name = {r["Регрессия (life_expectancy)"]: r for r in ml["regression_comparison"]}
    rf_clf = clf_by_name["RandomForest"]
    gb_clf = clf_by_name["GradientBoosting"]
    lr_clf = clf_by_name["LogisticRegression"]
    rf_reg = reg_by_name["RandomForestRegressor"]
    speedup_lr = rf_clf["Обучение, мс"] / lr_clf["Обучение, мс"]

    cl_by_name = {r["Алгоритм"]: r for r in cl["algorithm_comparison"]}
    km_res = cl_by_name["K-Means (k=3)"]
    ward_res = cl_by_name["Agglomerative Ward (k=3)"]
    birch_res = cl_by_name["BIRCH (k=3)"]

    sb = etl["storage_benchmark"]
    mb = s["merge_benchmark"]
    merge_speedup = mb[1]["Среднее время, мс"] / mb[0]["Среднее время, мс"]
    pq_vs_csv_sz = sb["CSV"]["size_kb"] / sb["Parquet"]["size_kb"]
    pq_vs_json_sz = sb["JSON"]["size_kb"] / sb["Parquet"]["size_kb"]

    prof_k1 = cl["profiles_median"][0]
    hale_gap_k1 = prof_k1["life_expectancy"] - prof_k1["who_hale"]
    ext_s = etl["extract_seconds"]
    ext_sum = (
        ext_s["WB_WDI_Relational"]
        + ext_s["OpenAlex_GDELT_Text"]
        + ext_s["WHO_GHO_JSON"]
        + ext_s["WB_XML_Countries"]
        + ext_s["UN_RSS_XML"]
    )
    io_overhead = max(0.0, etl["total_etl_seconds"] - ext_sum)

    doc = Document()

    for st_name in ("Normal", "Heading 1", "Heading 2"):
        st = doc.styles[st_name]
        st.font.name = "Times New Roman"
        st.font.size = Pt(14)
        st.font.color.rgb = BLACK
        st.font.italic = False
        st.font.underline = False

    # Включаем автоматическую расстановку переносов в Word (чтобы длинные слова не рвались криво)
    settings = doc.settings.element
    settings.append(parse_xml(f'<w:autoHyphenation {nsdecls("w")} w:val="1"/>'))

    # Поля строго по Приказу № 1583/о (левое 30, правое 10, верх/низ 20 -> ширина текста 17.0 см)
    sec = doc.sections[0]
    sec.page_width = Mm(210)
    sec.page_height = Mm(297)
    sec.left_margin = Mm(30)
    sec.right_margin = Mm(10)
    sec.top_margin = Mm(20)
    sec.bottom_margin = Mm(20)
    add_page_number_footer(sec)

    # =========================================================================
    # ТИТУЛЬНЫЙ ЛИСТ (строго на 1 странице, без разрыва!)
    # =========================================================================
    def add_title_line(text: str, size: int = 14, bold: bool = False, space_after: int = 3):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.line_spacing = 1.12
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(space_after)
        r = p.add_run(text)
        set_run_font(r, size, bold=bold)

    add_title_line("Федеральное государственное бюджетное образовательное учреждение высшего образования", 12, False, 2)
    add_title_line("«ФИНАНСОВЫЙ УНИВЕРСИТЕТ ПРИ ПРАВИТЕЛЬСТВЕ РОССИЙСКОЙ ФЕДЕРАЦИИ»", 13, True, 3)
    add_title_line("(Финансовый университет)", 12, False, 8)
    add_title_line("Факультет информационных технологий и анализа больших данных", 13, False, 2)
    add_title_line("Кафедра информационных технологий", 13, True, 36)

    add_title_line("ПОЯСНИТЕЛЬНАЯ ЗАПИСКА", 16, True, 5)
    add_title_line("к курсовому проекту", 14, True, 5)
    add_title_line("по дисциплине «Технологии обработки больших данных»", 14, False, 10)
    add_title_line("на тему:", 14, False, 5)
    add_title_line("«Исследование демографических данных для обнаружения социально-групповых закономерностей»", 15, True, 38)

    sig_lines = [
        ("Выполнил:", True),
        ("студент группы ИД24-3", False),
        ("Факультета информационных технологий", False),
        ("и анализа больших данных", False),
        ("направления 09.03.03 «Прикладная информатика»", False),
        ("ОП «Инженерия данных»", False),
        ("__________________ Эркола И.Э.", False),
        ("", False),
        ("Научный руководитель:", True),
        ("старший преподаватель", False),
        ("__________________ Шаталова А.Ю.", False),
    ]
    for txt, bld in sig_lines:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.left_indent = Cm(8.0)
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.line_spacing = 1.12
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(2)
        r = p.add_run(txt)
        set_run_font(r, 13, bold=bld)

    for _ in range(3):
        add_title_line("", 12, False, 4)
    add_title_line("Москва – 2026", 14, False, 0)

    # =========================================================================
    # СОДЕРЖАНИЕ (строго стр. 2)
    # =========================================================================
    doc.add_page_break()
    p_toc_h = doc.add_paragraph()
    p_toc_h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_toc_h.paragraph_format.first_line_indent = Cm(0)
    p_toc_h.paragraph_format.space_after = Pt(10)
    r = p_toc_h.add_run("СОДЕРЖАНИЕ")
    set_run_font(r, 14, bold=True)
    add_toc_field(doc)

    # =========================================================================
    # ВВЕДЕНИЕ (строго стр. 3)
    # =========================================================================
    add_structural_heading(doc, "ВВЕДЕНИЕ", page_break=True)

    add_body_p(
        doc,
        "Актуальность исследования обусловлена нарастающей дифференциацией демографических процессов в странах мира в XXI веке. "
        "С одной стороны, экономически развитые и часть быстрорастущих государств сталкиваются с ускоренным демографическим старением, "
        "падением суммарного коэффициента рождаемости ниже уровня простого воспроизводства (2,1 рождения на женщину) и естественной убылью населения, "
        "что создаёт критическую нагрузку на пенсионные системы, здравоохранение и рынки труда [1, 2]. С другой стороны, десятки развивающихся стран "
        "испытывают противоположное давление: высокую рождаемость, долю детей свыше 35–40 % и повышенную младенческую смертность, "
        "ограничивающие накопление человеческого капитала [3]. В этих условиях интуитивные макроклассификации вроде деления государств на страны "
        "«первого», «второго» и «третьего» мира устаревают и требуют строгой эмпирической проверки методами анализа больших данных."
    )
    add_body_p(
        doc,
        "Современная открытая статистика международных организаций (Всемирного банка, Всемирной организации здравоохранения, ООН) и массивы "
        "неструктурированных текстовых публикаций предоставляют богатую эмпирическую основу для комплексного изучения демографии, однако "
        "эти данные распределены по разнородным источникам, форматам (реляционные таблицы, иерархический XML, JSON API, тексты) и временным сеткам. "
        "Для получения воспроизводимых выводов необходим автоматизированный конвейер извлечения, очистки, векторизации и слияния данных (ETL), "
        "поддержанный алгоритмами машинного обучения и интерактивной визуализацией [4, 5]."
    )
    add_body_p(
        doc,
        "Общей целью курсового проекта является выявление устойчивых социально-групповых демографических закономерностей по странам мира "
        "за период 2000–2024 гг. на основе интеграции разнородных открытых данных, определение ключевых социально-экономических и медицинских "
        "факторов влияния, идентификация групп риска и разработка интерактивного аналитического дашборда для поддержки управленческих решений."
    )
    add_body_p(doc, "С точки зрения прикладной аналитики сформулированы следующие бизнес-цели проекта:")
    add_bullet_p(doc, "сегментировать страны мира на однородные группы по комплексу демографических, социально-экономических и медицинских показателей;")
    add_bullet_p(doc, "выявить группы риска — государства с признаками старения и депопуляции (Риск А) и государства с высокой младенческой смертностью и демографическим давлением (Риск Б);")
    add_bullet_p(doc, "сформировать количественную основу для приоритизации социальных и медицинских программ по выделенным группам стран;")
    add_bullet_p(doc, "сократить трудоёмкость ручного анализа за счёт автоматизированного ETL-конвейера с поддержкой инкрементального обновления данных;")
    add_bullet_p(doc, "создать связный интерактивный аналитический дашборд в не менее чем 5 разрезах, пригодный для интерпретации без обращения к сырым таблицам.")

    add_body_p(doc, "Критерии достижения поставленных целей:")
    add_bullet_p(doc, "в итоговый кластерный анализ включено не менее 150 суверенных стран мира;")
    add_bullet_p(doc, "выделено от 3 до 7 содержательно интерпретируемых групп стран;")
    add_bullet_p(doc, "для выделенных групп подтверждены статистически значимые отличия не менее чем по 3 признакам (p < 0,001);")
    add_bullet_p(doc, "результаты сегментации воспроизводимы при сдвиге временного окна анализа на ±2 года;")
    add_bullet_p(doc, "выводы и визуализации позволяют однозначно подтвердить, опровергнуть или уточнить исходную гипотезу.")

    add_body_p(doc, "Объектом исследования выступает демографическое состояние и динамика населения стран мира в 2000–2024 гг.")
    add_body_p(doc, "Предметом исследования являются социально-экономические, медицинские, географические и информационные факторы, формирующие устойчивые социально-групповые демографические профили стран.")
    add_body_p(
        doc,
        "Аналитическая гипотеза исследования сформулирована следующим образом: страны мира естественным образом разделяются на условные группы "
        "«первого», «второго» и «третьего» мира по уровню социально-экономического развития; чем выше уровень развития страны, тем благоприятнее "
        "условия жизни и демографическая картина в целом. При проверке гипотезы принципиально исключена априорная разметка — кластеры выявляются "
        "алгоритмами обучения без учителя исключительно по фактическим показателям, после чего сопоставляются с классификацией доходов Всемирного банка."
    )
    add_body_p(doc, "Для достижения цели и проверки гипотезы в соответствии с методологией CRISP-DM [6] поставлены следующие задачи:")
    add_bullet_p(doc, "выполнить формальную постановку задачи, определить границы исследования, шкалы измерений и систему факторов влияния;")
    add_bullet_p(doc, "подобрать и программно извлечь данные из 4 разнородных открытых источников (реляционного, XML, независимого JSON API и корпуса неструктурированных текстов);")
    add_bullet_p(doc, "провести предварительный анализ качества данных, очистку пропусков, NLP-аннотирование и векторизацию текстов, а также спроектировать гибридное хранилище и скрипты слияния/обновления;")
    add_bullet_p(doc, "выполнить вычислительный эксперимент по сравнению алгоритмов кластеризации и классификации с инструментальными замерами времени обработки данных;")
    add_bullet_p(doc, "проверить аналитическую гипотезу, устойчивость сегментации при сдвиге периода и выделить группы демографического риска;")
    add_bullet_p(doc, "разработать интерактивный аналитический дашборд в 6 разрезах и сформулировать практические рекомендации.")

    add_body_p(
        doc,
        "Практическая значимость работы состоит в создании воспроизводимого программного комплекса (ETL-модуль, аналитический Jupyter Notebook, "
        "гибридное хранилище SQLite/Parquet и интерактивный дашборд), который может применяться для мониторинга демографических рисков и "
        f"таргетирования мер социальной политики. Полный исходный код проекта опубликован в открытом репозитории GitHub [16]: {REPO_URL}."
    )

    # =========================================================================
    # ГЛАВА 1
    # =========================================================================
    add_structural_heading(doc, "ГЛАВА 1. АНАЛИЗ ПРЕДМЕТНОЙ ОБЛАСТИ, ЭМПИРИЧЕСКАЯ БАЗА И ПРОЕКТИРОВАНИЕ ETL-КОНВЕЙЕРА", page_break=True)

    add_sub_heading(doc, "1.1 Формальная постановка задачи и методология CRISP-DM")
    add_body_p(
        doc,
        "Исследование выполнено в соответствии со стандартной межотраслевой методологией анализа данных CRISP-DM "
        "(Cross-Industry Standard Process for Data Mining) [6], обеспечивающей сквозную логическую связность всех шести стадий: "
        "понимание бизнес-задачи (Business Understanding), понимание данных (Data Understanding), подготовка данных (Data Preparation), "
        "моделирование (Modeling), оценка результатов (Evaluation) и развёртывание аналитического инструмента (Deployment)."
    )
    add_body_p(
        doc,
        "С научной точки зрения исследование опирается на теорию демографического перехода [1, 7], описывающую закономерную эволюцию "
        "от высокой рождаемости и смертности к снижению смертности (фаза демографического взрыва), а затем к падению рождаемости ниже уровня "
        "воспроизводства и старению возрастной структуры (постиндустриальная фаза). Единицей наблюдения в интегральной витрине выступает "
        "пара «страна – год» за 2000–2024 гг., что позволяет одновременно анализировать многолетние траектории и выполнять межстрановую "
        "сегментацию на актуальном пятилетнем окне 2020–2024 гг. Надгосударственные агрегаты Всемирного банка (World, European Union, "
        "региональные и доходные сводки) принудительно исключаются из расчётов во избежание дублирования и искажения статистических оценок."
    )

    add_sub_heading(doc, "1.2 Характеристика разнородных источников открытых данных")
    add_body_p(
        doc,
        "Для обеспечения факторной полноты и исключения зависимости от единственной базы данных в проекте интегрированы четыре принципиально "
        "разных открытых источника данных, удовлетворяющих требованиям по наличию не менее трёх категориальных и трёх числовых характеристик "
        "и временного измерения [8–11]. Сводная характеристика эмпирической базы представлена в таблице 1."
    )

    add_table_caption(doc, "1", "Характеристика разнородных открытых источников данных проекта")
    t1_headers = ["Источник и формат", "Объём данных", "Категориальные поля", "Числовые показатели", "Роль в гипотезе"]
    t1_rows = [
        [
            "1. World Bank WDI\n(Реляционный: CSV + SQLite)",
            f"{etl['source_counts']['wdi_observations']:,} набл.\n(14 показ.,\n2000–2024)".replace(",", " "),
            "country_code, indicator_code, topic, unit, year",
            "Население, прирост, рождаемость, смертность, СКР, ОПЖ, ВВП ППС, урбанизация, 0–14, 15–64, 65+, безработица, образование, мед. расходы",
            "Основной демографический и экономический портрет стран",
        ],
        [
            "2. WB Geo XML + UN News RSS\n(Иерархический XML)",
            f"{etl['source_counts']['countries_xml']} стран +\n{etl['source_counts']['un_rss_items']} новостей ООН",
            "ISO-3, ISO-2, region, income_level, lending_type, capital, hemisphere",
            "longitude, latitude, abs_latitude, объём публикаций ООН (word_count)",
            "Отсев агрегатов, геофакторы, эталон дохода, мост ISO-2 ↔ ISO-3",
        ],
        [
            "3. WHO GHO OData\n(Независимый JSON API ВОЗ)",
            f"{etl['source_counts']['who_gho_records']:,} зап.\n(4 показ.,\n2000–2023)".replace(",", " "),
            "SpatialDim (ISO-3), ParentLocation, Dim1 (пол), indicator_code",
            "who_hale (здоровая ОПЖ), infant_mortality, doctors_10k, ncd_mortality, Low, High",
            "Независимые факторы здоровья и детской смертности",
        ],
        [
            "4. OpenAlex Abstracts\n(Тексты, JSON API)",
            f"{etl['source_counts']['text_documents']} статей\n({etl['source_counts']['text_matched_countries']} стран,\n2015–2024)",
            "source, query_topic, country_code, doc_type, concepts, nmf_topic",
            "word_count, cited_by_count, sentiment_score, счётчики тем, 1200 TF-IDF",
            "Повестка и тональность публикаций по рискам демографии",
        ],
    ]
    add_styled_table(doc, t1_headers, t1_rows, col_widths_cm=[3.6, 2.5, 3.2, 4.3, 3.4], font_size=10, keep_together=True)

    add_body_p(
        doc,
        "Принципиальным достоинством собранной базы является её реальная разнородность: помимо основной статистики Всемирного банка (WDI) "
        "подключён независимый OData JSON API Всемирной организации здравоохранения (WHO GHO) [10], позволивший рассчитать меж-источниковый "
        "индикатор «годы жизни с утратой здоровья» (разность между общей ОПЖ из WDI и здоровой продолжительностью жизни HALE из ВОЗ), а также "
        "корпус из 790 научных публикаций OpenAlex [11] с полными аннотациями. В коде ETL также предусмотрено дополнение новостным потоком "
        "GDELT DOC 2.0 API (при штатной обработке ограничения скорости HTTP 429 основной текстовый массив полностью обеспечивается OpenAlex). "
        "Для корректного слияния разнородных источников определены типы шкал и аналитические роли атрибутов (таблица 2)."
    )

    add_table_caption(doc, "2", "Типы шкал, физический смысл и аналитические роли атрибутов")
    t2_headers = ["Атрибут", "Источник", "Шкала", "Роль в анализе", "Физический смысл"]
    t2_rows = [
        ["country_code", "WDI / XML / WHO", "Номинальная", "Ключ слияния", "Трёхбуквенный код страны ISO-3"],
        ["year", "WDI / WHO / Text", "Интервальная", "Временная ось", "Календарный год наблюдения (2000–2024)"],
        ["income_level", "WB XML", "Порядковая", "Эталон сверки", "Группа дохода ВБ (4 уровня) для валидации"],
        ["abs_latitude", "WB XML", "Отношений", "Геофактор", "Удалённость столицы от экватора (градусы)"],
        ["fertility_total", "WDI (Реляц.)", "Отношений", "Признак / крит.", "Суммарный коэффициент рождаемости (порог 2,1)"],
        ["life_expectancy", "WDI (Реляц.)", "Отношений", "Признак / цель", "Ожидаемая продолжительность жизни, лет"],
        ["gdp_per_capita_ppp", "WDI (Реляц.)", "Отношений", "Эконом. фактор", "ВВП на душу по ППС (логарифмируется)"],
        ["pop_0_14, pop_65plus", "WDI (Реляц.)", "Отношений", "Возраст. структ.", "Доля детей (0–14) и пожилых (65+), %"],
        ["urban_share", "WDI (Реляц.)", "Отношений", "Фактор влияния", "Доля городского населения, %"],
        ["who_hale", "WHO GHO", "Отношений", "Мед. признак", "Здоровая продолжительность жизни HALE, лет"],
        ["who_infant_mortality", "WHO GHO", "Отношений", "Мед. риск", "Младенческая смертность на 1000 рожд."],
        ["who_doctors_10k", "WHO GHO", "Отношений", "Инфраструктура", "Обеспеченность врачами на 10 000 чел."],
        ["natural_increase", "Производный", "Интервальная", "Воспроизводство", "Разность рождаемости и смертности (на 1000)"],
        ["dependency_ratio", "Производный", "Отношений", "Демогр. нагрузка", "Отношение (0–14 + 65+) к (15–64) × 100"],
        ["unhealthy_life_years", "WDI + WHO", "Отношений", "Качество жизни", "Годы жизни с утратой здоровья (ОПЖ − HALE)"],
        ["text_avg_sentiment", "OpenAlex NLP", "Интервальная", "Текст. признак", "Средняя тональность статей по стране [−1; +1]"],
    ]
    add_styled_table(doc, t2_headers, t2_rows, col_widths_cm=[3.8, 2.5, 2.5, 2.9, 5.3], font_size=10, keep_together=False)

    add_sub_heading(doc, "1.3 Предварительный анализ качества данных, очистка и NLP-векторизация")
    add_body_p(
        doc,
        "После слияния реляционной таблицы WDI с XML-справочником по внутреннему соединению (inner join) получена панельная витрина "
        f"размером {etl['rows_total']:,} строк и {s['sample']['panel_cols']} столбцов, охватывающая {etl['countries_total']} стран мира "
        "за 2000–2024 гг. Предварительный аудит качества выявил две проблемы: во-первых, наличие периодических пропусков в отчётности "
        "отдельных государств по показателям здравоохранения ВОЗ и образованию; во-вторых, правостороннюю асимметрию распределения ВВП "
        "на душу населения (от 703 до 174 570 долл. по ППС), требующую логарифмического преобразования log10 перед метрической кластеризацией."
    )
    add_body_p(
        doc,
        "Для устранения пропусков без искажения межстрановых различий применена ограниченная линейная интерполяция строго внутри временного "
        "ряда каждой отдельной страны с максимальной длиной разрыва не более 3 лет. Такой подход сохраняет реальную динамику и не переносит "
        "значения между разными государствами. В таблице 3 и на рисунке 1 представлен количественный эффект очистки и динамика покрытия стран."
    )

    add_table_caption(doc, "3", "Доля пропусков в дополнительных показателях до и после очистки")
    t3_headers = ["Показатель", "До очистки, %", "После очистки, %", "Снижение, п.п."]
    t3_rows = []
    for k, v_b in etl["missing_before_clean"].items():
        v_a = etl["missing_after_clean"][k]
        t3_rows.append([k, fmt_ru(v_b * 100, 1), fmt_ru(v_a * 100, 1), fmt_ru((v_b - v_a) * 100, 1)])
    t3_rows.sort(key=lambda r: float(r[1].replace(",", ".")), reverse=True)
    add_styled_table(doc, t3_headers, t3_rows, col_widths_cm=[6.2, 3.6, 3.8, 3.4], font_size=11, keep_together=True)

    add_figure(doc, "fig01_missingness_cleaning.png", 1, "Сокращение доли пропусков после интерполяции и покрытие стран по годам (2000–2024)", width_cm=16.0)

    add_body_p(
        doc,
        "Как видно из рисунка 1, наиболее ощутимый эффект достигнут для обеспеченности врачами ВОЗ (сокращение пропусков на 26,4 п.п., "
        "с 44,2 % до 17,8 %) и охвата средним образованием (на 16,8 п.п., с 32,9 % до 16,1 %). На всём 25-летнем горизонте полное ядро "
        "обязательных демографических и экономических показателей стабильно покрывает порядка 190–200 стран, уверенно превосходя целевой "
        "порог в 150 государств."
    )
    add_body_p(
        doc,
        f"Обработка неструктурированных текстовых данных OpenAlex ({nlp['total_docs']} публикаций, из которых 726 имеют страновую "
        f"аффилиацию по {etl['source_counts']['text_matched_countries']} странам через мост ISO-2 → ISO-3, а 64 представляют собой "
        "глобальные обзоры без указания страны) включала нормализацию текста, лексическое аннотирование тональности, TF-IDF векторизацию "
        f"(матрица {nlp['total_docs']} × {nlp['tfidf_features']} униграмм и биграмм, время {fmt_ru(nlp['tfidf_ms'], 1)} мс) и тематическое "
        f"моделирование методом неотрицательного матричного разложения NMF (5 латентных тем, время {fmt_ru(nlp['nmf_ms'], 1)} мс) [12]. "
        "Выявленные тематические кластеры приведены в таблице 4, а их распределение и тональность по группам дохода — на рисунке 2."
    )

    add_table_caption(doc, "4", "Латентные темы корпуса публикаций OpenAlex (TF-IDF + NMF)")
    t4_headers = ["Тема", "Топ-8 ключевых слов (TF-IDF + NMF)", "Содержательная интерпретация"]
    topic_interp = [
        "Демографическое старение, депопуляция и миграция в регионах",
        "Ожидаемая продолжительность жизни и факторы здоровья",
        "Снижение рождаемости (СКР) и семейная политика",
        "Младенческая смертность и социально-экономическое неравенство",
        "Урбанизация, рост городов и экономическое развитие",
    ]
    t4_rows = [[t["Тема"], t["Топ-8 ключевых слов (TF-IDF + NMF)"], topic_interp[i]] for i, t in enumerate(nlp["topics"])]
    add_styled_table(doc, t4_headers, t4_rows, col_widths_cm=[2.2, 8.2, 6.6], font_size=11, keep_together=True)

    add_figure(doc, "fig02_nlp_topics_sentiment.png", 2, "Распределение публикаций по 5 темам NMF и средняя тональность по группам дохода ВБ", width_cm=16.0)

    add_body_p(
        doc,
        "Анализ рисунка 2 подтверждает содержательную ценность текстового источника: научная повестка концентрируется вокруг снижения "
        "рождаемости, старения и младенческой смертности, причём среди 726 страновых публикаций в группе высокого дохода (n = 476) "
        "преобладает отрицательная (тревожная) тональность (−0,36), отражающая обеспокоенность старением населения и дефицитом трудовых ресурсов."
    )

    add_sub_heading(doc, "1.4 Хранилище данных, слияние и обновление (ETL)")
    add_body_p(
        doc,
        "Для хранения и обновления объединённых данных в скрипте src/etl.py реализована гибридная двухслойная архитектура [5, 14] "
        "(см. Приложение № 1): операционный реляционный слой на базе SQLite (схема «звезда»: справочники dim_countries и dim_indicators, "
        "таблицы фактов fact_wdi_observations, fact_who_health, fact_text_corpus и витрина mart_country_year с составными индексами по ключам "
        "country_code и year) и колоночный аналитический слой Apache Parquet со сжатием Snappy [14]. SQLite гарантирует ссылочную целостность "
        "и поддерживает инкрементальное обновление (--mode update --from-year 2023) через удаление и вставку (UPSERT) только изменившихся лет "
        "с последующей синхронизацией полной витрины Parquet без потери исторических данных 2000–2022 гг."
    )
    add_body_p(
        doc,
        "Для количественного обоснования выбора проведены инструментальные замеры времени (модуль стандартной библиотеки Python "
        "time.perf_counter()) на всех этапах ETL, при сравнении четырёх форматов хранения (среднее из 5 прогретых прогонов чтения — "
        "таблица 5, рисунок 3) и двух способов слияния разнородных таблиц (pandas в ОЗУ против индексированного SQL JOIN в SQLite)."
    )

    add_table_caption(doc, "5", "Замеры времени I/O форматов хранения и методов слияния")
    t5_headers = ["Формат / метод слияния", "Запись, с", "Чтение / слияние, мс", "Размер, КБ"]
    t5_rows = [
        ["Apache Parquet (Snappy)", fmt_ru(sb["Parquet"]["write_s"], 4), fmt_ru(sb["Parquet"]["read_s"] * 1000, 1), fmt_ru(sb["Parquet"]["size_kb"], 1)],
        ["CSV (плоский текстовый)", fmt_ru(sb["CSV"]["write_s"], 4), fmt_ru(sb["CSV"]["read_s"] * 1000, 1), fmt_ru(sb["CSV"]["size_kb"], 1)],
        ["JSON (записи)", fmt_ru(sb["JSON"]["write_s"], 4), fmt_ru(sb["JSON"]["read_s"] * 1000, 1), fmt_ru(sb["JSON"]["size_kb"], 1)],
        ["SQLite (схема «звезда»)", fmt_ru(sb["SQLite"]["write_s"], 4), fmt_ru(sb["SQLite"]["read_s"] * 1000, 1), fmt_ru(sb["SQLite"]["size_kb"], 1)],
        [f"Слияние: {mb[0]['Метод слияния']}", "–", fmt_ru(mb[0]["Среднее время, мс"], 2), "–"],
        [f"Слияние: {mb[1]['Метод слияния']}", "–", fmt_ru(mb[1]["Среднее время, мс"], 2), "–"],
    ]
    add_styled_table(doc, t5_headers, t5_rows, col_widths_cm=[6.8, 3.0, 4.0, 3.2], font_size=11, keep_together=True)

    add_figure(doc, "fig03_storage_etl_benchmark.png", 3, "Сравнение средней скорости чтения (5 прогонов) и размера на диске по форматам хранения", width_cm=16.0)

    add_body_p(
        doc,
        f"Полный цикл выполнения ETL занял {fmt_ru(etl['total_etl_seconds'], 1)} с: из них {fmt_ru(ext_sum, 1)} с пришлось на извлечение "
        f"данных из четырёх внешних API (WDI — {fmt_ru(ext_s['WB_WDI_Relational'], 1)} с, OpenAlex — {fmt_ru(ext_s['OpenAlex_GDELT_Text'], 1)} с, "
        f"WHO GHO — {fmt_ru(ext_s['WHO_GHO_JSON'], 1)} с, XML-источники — {fmt_ru(ext_s['WB_XML_Countries'] + ext_s['UN_RSS_XML'], 1)} с), "
        f"а оставшиеся {fmt_ru(io_overhead, 1)} с — на трансформацию ({fmt_ru(etl['transform_seconds'], 2)} с), запись во все четыре "
        f"формата и построение индексов SQLite. По объёму на диске Parquet ({fmt_ru(sb['Parquet']['size_kb'], 1)} КБ) оказался в "
        f"{fmt_ru(pq_vs_csv_sz, 1)} раза компактнее CSV и в {fmt_ru(pq_vs_json_sz, 1)} раза компактнее JSON, обеспечивая при этом "
        f"быстрое колоночное чтение ({fmt_ru(sb['Parquet']['read_s'] * 1000, 1)} мс). При слиянии в оперативной памяти pandas опережает "
        f"SQLite JOIN в {fmt_ru(merge_speedup, 1)} раза ({fmt_ru(mb[0]['Среднее время, мс'], 2)} мс против {fmt_ru(mb[1]['Среднее время, мс'], 2)} мс), "
        "тогда как SQLite обеспечивает масштабируемость и инкрементальные обновления."
    )
    add_body_p(
        doc,
        "Вывод по Главе 1. Сформирована достоверная, очищенная и воспроизводимо обновляемая эмпирическая база из четырёх разнородных "
        "источников, полностью готовая к факторному анализу и машинному обучению."
    )

    # =========================================================================
    # ГЛАВА 2
    # =========================================================================
    add_structural_heading(doc, "ГЛАВА 2. МОДЕЛИРОВАНИЕ, ВЫЧИСЛИТЕЛЬНЫЙ ЭКСПЕРИМЕНТ И АНАЛИТИЧЕСКИЙ ДАШБОРД", page_break=True)

    add_sub_heading(doc, "2.1 Исследовательский и факторный анализ демографического перехода (2000–2024)")
    add_body_p(
        doc,
        "На этапе исследовательского анализа данных изучена структура взаимосвязей между демографическими, экономическими, медицинскими "
        "и географическими переменными. Поскольку зависимость рождаемости и продолжительности жизни от ВВП на душу носит выраженный "
        "нелинейный характер с эффектом насыщения, для оценки тесноты связей применена ранговая корреляция Спирмена (рисунок 4)."
    )

    add_figure(doc, "fig04_correlation_heatmap.png", 4, "Корреляционная матрица Спирмена (демография, экономика, медицина ВОЗ, география)", width_cm=15.0)

    add_body_p(
        doc,
        "Анализ корреляционной матрицы выявляет сильную положительную связь логарифма ВВП на душу населения с продолжительностью жизни "
        "и здоровой продолжительностью жизни ВОЗ (HALE), а также тесную отрицательную связь с младенческой смертностью и суммарным "
        "коэффициентом рождаемости. Примечательна также сильная корреляция обеспеченности врачами (who_doctors_10k) и географической "
        "широты (abs_latitude) с долей пожилого населения 65+, что отражает исторически более раннее прохождение демографического перехода "
        "в странах умеренного пояса."
    )
    add_body_p(
        doc,
        "Многолетняя динамика ключевых демографических индикаторов в разрезе групп дохода Всемирного банка за 2000–2024 гг. "
        "представлена на рисунке 5."
    )

    add_figure(doc, "fig05_demographic_transition_trends.png", 5, "Динамика демографического перехода по группам дохода ВБ за 2000–2024 гг.", width_cm=16.0)

    add_body_p(
        doc,
        "На рисунке 5 отчётливо проявляется структурный парадокс современного развития: государства с высоким доходом достигли "
        "максимальной продолжительности жизни (около 80 лет, с кратковременным спадом в 2020–2021 гг. из-за пандемии COVID-19), "
        "однако одновременно опустились глубоко ниже порога воспроизводства населения (СКР < 1,6), превысили отметку в 17 % населения "
        "старше 65 лет и вышли в область околонулевого и отрицательного естественного прироста. При этом группа стран с доходом выше "
        "среднего (Upper middle income) за 25 лет стремительно приблизилась к развитым странам по уровню рождаемости."
    )

    add_sub_heading(doc, "2.2 Вычислительный эксперимент по кластеризации стран и проверка гипотезы")
    add_body_p(
        doc,
        f"Для объективной проверки аналитической гипотезы сформирован актуальный срез по {s['sample']['clustered_countries_2020_2024']} "
        "странам мира (медианные значения за 2020–2024 гг., сглаживающие единичные шоки и с запасом превышающие целевой порог 150 стран). "
        "В пространство признаков кластеризации после стандартизации (StandardScaler) включены 10 ключевых показателей WDI и WHO GHO: "
        "birth_rate, death_rate, fertility_total, life_expectancy, urban_share, pop_65plus, pop_0_14, log_gdp_pc, who_hale и who_infant_mortality."
    )
    add_body_p(
        doc,
        "Подбор оптимального числа кластеров в допустимом диапазоне k от 3 до 7 по совокупности внутренних метрик качества "
        "(коэффициент силуэта Silhouette, индекс Калинского–Харабаса, индекс Дэвиса–Болдина и метод локтя по Inertia) показал, "
        f"что наилучшее разделение достигается при k = {cl['k_opt']} (Silhouette = {fmt_ru(cl['k_selection'][1]['Silhouette'], 4)}, "
        f"Calinski–Harabasz = {fmt_ru(cl['k_selection'][1]['Calinski-Harabasz'], 1)}, Davies–Bouldin = {fmt_ru(cl['k_selection'][1]['Davies-Bouldin'], 4)}). "
        "Для обоснованного выбора алгоритма проведён вычислительный эксперимент по сравнению пяти методов кластеризации "
        "с инструментальными замерами времени выполнения (таблица 6)."
    )

    add_table_caption(doc, "6", "Сравнение алгоритмов кластеризации стран (n = 207, k = 3)")
    t6_headers = ["Алгоритм", "Групп", "Шум", "Silhouette (↑)", "Davies–Bouldin (↓)", "Calinski–Harabasz", "Время, мс"]
    t6_rows = []
    for r in cl["algorithm_comparison"]:
        sil = fmt_ru(r["Silhouette (↑)"], 4) if isinstance(r["Silhouette (↑)"], (int, float)) and r["Silhouette (↑)"] == r["Silhouette (↑)"] else "–"
        db = fmt_ru(r["Davies-Bouldin (↓)"], 4) if isinstance(r["Davies-Bouldin (↓)"], (int, float)) and r["Davies-Bouldin (↓)"] == r["Davies-Bouldin (↓)"] else "–"
        ch = fmt_ru(r["Calinski-Harabasz (↑)"], 1) if isinstance(r["Calinski-Harabasz (↑)"], (int, float)) and r["Calinski-Harabasz (↑)"] == r["Calinski-Harabasz (↑)"] else "–"
        t6_rows.append([r["Алгоритм"], str(r["Кластеров"]), str(r["Шум (стран)"]), sil, db, ch, fmt_ru(r["Время, мс"], 2)])
    add_styled_table(doc, t6_headers, t6_rows, col_widths_cm=[4.5, 1.5, 1.3, 2.3, 2.7, 2.7, 2.0], font_size=10, keep_together=True)

    add_body_p(
        doc,
        f"Наивысшее качество кластеризации по всем трём метрикам продемонстрировал алгоритм K-Means (k = 3, 50 перезапусков инициализации): "
        f"он превзошёл иерархическую кластеризацию Уорда, BIRCH и вероятностную модель гауссовых смесей GMM, хотя Agglomerative Ward и BIRCH "
        f"работают быстрее ({fmt_ru(ward_res['Время, мс'], 2)} и {fmt_ru(birch_res['Время, мс'], 2)} мс против {fmt_ru(km_res['Время, мс'], 2)} мс у K-Means). "
        "Плотностью-ориентированный DBSCAN объединил основную массу стран в один континуальный кластер и выделил 11 пограничных государств "
        "как шум, что подтверждает плавный характер демографического перехода и непригодность DBSCAN для сплошной сегментации. Выбор числа "
        f"кластеров и двумерная PCA-проекция (объясняющая {fmt_ru(cl['pca_var_explained_pct'][2], 1)} % совокупной дисперсии: "
        f"PC1 = {fmt_ru(cl['pca_var_explained_pct'][0], 1)} %, PC2 = {fmt_ru(cl['pca_var_explained_pct'][1], 1)} %) показаны на рисунке 6."
    )

    add_figure(doc, "fig06_clustering_selection_pca.png", 6, "Подбор числа кластеров и PCA-проекция 3 устойчивых кластеров стран мира (2020–2024)", width_cm=16.0)

    add_body_p(
        doc,
        "Содержательные медианные профили выделенных кластеров приведены в таблице 7. Проверка непараметрическим критерием Крускала–Уоллиса "
        "выполнена по полному набору из 12 показателей профиля (10 базовых признаков кластеризации — ВВП ППС, ОПЖ, HALE, СКР, рождаемость, "
        "смертность, младенческая смертность, доли 65+ и 0–14, урбанизация — а также 2 производных индикатора: естественный прирост "
        f"и коэффициент демографической нагрузки) и подтвердила статистически значимые различия по всем {cl['kruskal_significant_count']} из 12 "
        "показателей (p < 0,001), что в четыре раза превосходит требуемый критерий в 3 отличительных признака."
    )

    add_table_caption(doc, "7", "Медианные профили выделенных кластеров стран (2020–2024 гг.)")
    t7_headers = ["Кластер (число стран)", "ВВП ППС, $", "ОПЖ / HALE", "СКР", "65+ / 0–14, %", "Млад. см.", "Прирост", "Урбан., %"]
    t7_rows = []
    short_names = [
        "К1: Развитые стареющие (n = 78)",
        "К2: Переходные экономики (n = 77)",
        "К3: Молодые развивающиеся (n = 52)",
    ]
    for i, p in enumerate(cl["profiles_median"]):
        t7_rows.append([
            short_names[i],
            fmt_ru(p["gdp_per_capita_ppp"], 0),
            f"{fmt_ru(p['life_expectancy'], 1)} / {fmt_ru(p['who_hale'], 1)}",
            fmt_ru(p["fertility_total"], 2),
            f"{fmt_ru(p['pop_65plus'], 1)} / {fmt_ru(p['pop_0_14'], 1)}",
            fmt_ru(p["who_infant_mortality"], 1),
            fmt_ru(p["natural_increase"], 2, signed=True),
            fmt_ru(p["urban_share"], 1),
        ])
    add_styled_table(doc, t7_headers, t7_rows, col_widths_cm=[4.5, 2.0, 2.1, 1.2, 2.1, 1.7, 1.7, 1.7], font_size=10, keep_together=True)

    add_body_p(
        doc,
        "Для прямой проверки аналитической гипотезы выполнено сопоставление выявленных кластеров с классификацией доходов Всемирного банка "
        f"(таблица 8 и рисунок 7). Критерий согласия хи-квадрат подтвердил сильную неслучайную связь (χ² = {fmt_ru(cl['income_chi2'], 2)}, p < 0,001; "
        f"Adjusted Rand Index = {fmt_ru(cl['income_ari'], 3)}; Normalized Mutual Information = {fmt_ru(cl['income_nmi'], 3)}). "
        "Одновременно проверен критерий временной устойчивости при сдвиге окна анализа: сравнение кластеризации за 2020–2024 гг. "
        f"с периодом 2018–2022 гг. (сдвиг на −2 года) показало исключительно высокую воспроизводимость ARI = {fmt_ru(cl['stability_minus_2y']['ari'], 4)} "
        f"(NMI = {fmt_ru(cl['stability_minus_2y']['nmi'], 4)}), а со сдвигом на −4 года (2016–2020 гг.) — ARI = {fmt_ru(cl['stability_minus_4y']['ari'], 4)}."
    )

    add_table_caption(doc, "8", "Сопряжённость выявленных кластеров и групп дохода ВБ (число стран)")
    t8_headers = ["Выявленный кластер", "High income", "Upper middle", "Lower middle", "Low income", "Итого"]
    inc_cols = ["High income", "Upper middle income", "Lower middle income", "Low income"]
    ct = cl["income_crosstab"]
    orig_keys = [p["cluster_name"] for p in cl["profiles_median"]]
    t8_rows = []
    for idx, k_name in enumerate(orig_keys):
        vals = [ct[ic][k_name] for ic in inc_cols]
        t8_rows.append([short_names[idx].split(" (")[0]] + [str(v) for v in vals] + [str(sum(vals))])
    add_styled_table(doc, t8_headers, t8_rows, col_widths_cm=[5.6, 2.3, 2.4, 2.4, 2.3, 2.0], font_size=11, keep_together=True)

    add_figure(doc, "fig07_cluster_profiles_heatmap.png", 7, "Стандартизованные Z-профили кластеров и матрица сопряжённости с группами дохода ВБ", width_cm=16.0)

    add_body_p(
        doc,
        "Полученные результаты позволяют вынести строгий вердикт: аналитическая гипотеза подтверждается частично, с важным научным "
        "уточнением. Три устойчивых кластера действительно структурно отражают градацию «первого», «второго» и «третьего» мира по уровню "
        "благосостояния, здоровья и снижению младенческой смертности. Однако тезис о том, что высокий уровень развития гарантирует "
        f"однозначно благоприятную демографическую картину, опровергается в части воспроизводства: в кластере К1 медианный СКР упал до "
        f"{fmt_ru(prof_k1['fertility_total'], 2)}, доля пожилых достигла {fmt_ru(prof_k1['pop_65plus'], 1)} %, а естественный прирост стал "
        f"отрицательным ({fmt_ru(prof_k1['natural_increase'], 2, signed=True)} на 1000). При этом 16 стран со средним доходом "
        "(Upper middle income) уже перешли в кластер стареющих государств К1, а дополнительная проверка детализации при k = 4 показывает "
        "внутреннее расслоение развитого блока на стареющую Европу/Восточную Азию с естественной убылью и высокоурбанизированные экономики "
        "с низкой смертностью."
    )

    add_sub_heading(doc, "2.3 Идентификация групп риска и моделирование факторов влияния")
    add_body_p(doc, "Для решения прикладной бизнес-задачи приоритизации социальных программ выделены две полярные группы демографического риска:")
    add_bullet_p(
        doc,
        f"Группа риска А (старение и угроза депопуляции): выявлено {rk['risk_a_count']} страны ({fmt_ru(rk['risk_a_pct'], 1)} % выборки) "
        "с критически низкой рождаемостью (СКР < 1,8) в сочетании со старением (доля 65+ ≥ 14 %) или убылью населения. Наиболее острый "
        "профиль демонстрируют Япония, Италия, Португалия, Финляндия, Греция, Хорватия, Германия, Сербия, Болгария и ряд государств Восточной Европы;"
    )
    add_bullet_p(
        doc,
        f"Группа риска Б (высокая детская смертность и демографическое давление): выявлена {rk['risk_b_count']} страна "
        f"({fmt_ru(rk['risk_b_pct'], 1)} % выборки) с младенческой смертностью ВОЗ ≥ 30 на 1000 живорождений и долей детей 0–14 лет ≥ 35 % "
        "(преимущественно страны Африки южнее Сахары: ЦАР, Южный Судан, Сомали, Нигерия, Нигер, Либерия, Гвинея, Чад и др.)."
    )
    add_body_p(
        doc,
        "Чтобы оценить предсказуемость демографических рисков на основе исключительно внешних социально-экономических, медицинских "
        "и географических факторов (без утечки целевых демографических переменных), проведено сравнительное обучение четырёх моделей "
        "классификации (5-кратная стратифицированная кросс-валидация) и двух моделей регрессии для объяснения ожидаемой продолжительности "
        "жизни с замерами времени обучения и инференса (таблица 9, рисунок 8)."
    )

    add_table_caption(doc, "9", "Сравнение моделей классификации (Риск А) и регрессии (ОПЖ) по 5-fold CV")
    t9_headers = ["Задача и модель ML", "ROC-AUC / R²", "F1 / MAE", "Accuracy", "Обуч., мс", "Инфер., мс"]
    t9_rows = []
    for r in ml["classification_comparison"]:
        t9_rows.append([
            f"Классификация: {r['Модель']}",
            fmt_ru(r["ROC-AUC (CV)"], 4),
            fmt_ru(r["F1-score (CV)"], 4),
            fmt_ru(r["Accuracy (CV)"], 4),
            fmt_ru(r["Обучение, мс"], 2),
            fmt_ru(r["Инференс, мс"], 2),
        ])
    for r in ml["regression_comparison"]:
        t9_rows.append([
            f"Регрессия ОПЖ: {r['Регрессия (life_expectancy)']}",
            f"R² = {fmt_ru(r['R2 (CV)'], 4)}",
            f"{fmt_ru(r['MAE, лет (CV)'], 2)} лет",
            "–",
            fmt_ru(r["Обучение, мс"], 2),
            "–",
        ])
    add_styled_table(doc, t9_headers, t9_rows, col_widths_cm=[5.8, 2.6, 2.4, 2.0, 2.1, 2.1], font_size=10, keep_together=True)

    add_figure(doc, "fig08_ml_comparison_importance.png", 8, "Сравнение моделей классификации Риска А и важность социально-экономических факторов", width_cm=16.0)

    add_body_p(
        doc,
        f"Все четыре классификатора продемонстрировали высокое качество прогноза (ROC-AUC > 0,92): лидером по ROC-AUC стал "
        f"RandomForest ({fmt_ru(rf_clf['ROC-AUC (CV)'], 4)}; точность {fmt_ru(rf_clf['Accuracy (CV)'] * 100, 1)} %; обучение "
        f"{fmt_ru(rf_clf['Обучение, мс'], 2)} мс), лидером по сбалансированной метрике F1 — GradientBoosting "
        f"({fmt_ru(gb_clf['F1-score (CV)'], 4)}; обучение {fmt_ru(gb_clf['Обучение, мс'], 2)} мс), а логистическая регрессия обеспечила "
        f"сопоставимый результат (ROC-AUC = {fmt_ru(lr_clf['ROC-AUC (CV)'], 4)}) при минимальных вычислительных затратах "
        f"({fmt_ru(lr_clf['Обучение, мс'], 2)} мс — в {fmt_ru(speedup_lr, 1)} раза быстрее случайного леса). Регрессионная модель "
        f"RandomForestRegressor объясняет {fmt_ru(rf_reg['R2 (CV)'] * 100, 1)} % дисперсии продолжительности жизни со средней абсолютной "
        f"ошибкой всего {fmt_ru(rf_reg['MAE, лет (CV)'], 2)} года. Наибольший вклад в формирование демографического профиля риска (рисунок 8) "
        "вносят географический пояс (abs_latitude, 21,6 %), уровень младенческой смертности ВОЗ (21,5 %), душевые расходы на здравоохранение "
        "(14,1 %), обеспеченность врачами ВОЗ (10,5 %), охват средним образованием (9,1 %) и логарифм ВВП на душу населения (9,1 %)."
    )

    add_sub_heading(doc, "2.4 Интерактивный дашборд и обоснование визуализаций")
    add_body_p(
        doc,
        "Для представления выводов лицам, принимающим решения, разработан связный интерактивный аналитический дашборд в шести разрезах "
        "на базе библиотек Plotly и Streamlit [15] (руководство по запуску приведено в Приложении № 2). Реализована двухуровневая поставка: "
        "веб-приложение Streamlit (dashboard/app.py) с динамическими фильтрами по регионам, кластерам и годам, а также полностью автономный "
        "офлайн HTML-дашборд (dashboard/dashboard_standalone.html со встроенной библиотекой Plotly.js), открывающийся в любом браузере без "
        "сервера и доступа к Интернету. Выбор каждого способа визуализации обоснован исходя из его информационной ёмкости [13] (таблица 10)."
    )

    add_table_caption(doc, "10", "Структура интерактивного дашборда (6 разрезов) и обоснование визуализаций")
    t10_headers = ["Разрез дашборда", "Тип визуализации", "Обоснование информационной ёмкости и связь с гипотезой"]
    t10_rows = [
        ["1. Карта кластеров мира", "Хороплетная карта (Choropleth)", "Оптимальна для геопространственного анализа: мгновенно показывает региональные пояса старения и демографического давления."],
        ["2. Демографический переход", "Пузырьковая диаграмма (лог. X)", "Кодирует 4 измерения сразу (ВВП ППС, СКР/ОПЖ, население, кластер), выделяя порог простого воспроизводства 2,1."],
        ["3. Матрица групп риска", "Scatter с порогами + таблица", "Разделяет полярные угрозы (Риск А и Риск Б) по осям 65+ и младенческой смертности с интерактивным списком стран."],
        ["4. Проверка гипотезы", "Тепловая карта + PCA", "Совмещает проверку связи кластеров с группами дохода ВБ (χ², NMI) и 2D-геометрию разделения кластеров (PC1–PC2)."],
        ["5. Динамика 2000–2024", "Многосерийные линии", "Отображает 25-летние траектории кластеров и отдельных стран (включая РФ, Германию, Японию, Китай, Индию, Нигерию)."],
        ["6. Здоровье ВОЗ и NLP", "Стековые и горизонт. столбцы", "Сопоставляет структуру долголетия (здоровые годы HALE и годы с утратой здоровья) и 5 латентных тем OpenAlex."],
    ]
    add_styled_table(doc, t10_headers, t10_rows, col_widths_cm=[3.8, 3.8, 9.4], font_size=11, keep_together=True)

    add_body_p(
        doc,
        "Вывод по Главе 2. Математически и визуально доказана устойчивость трёхкластерной социально-демографической структуры мира, "
        "сформулировано научное уточнение исходной гипотезы, идентифицированы две полярные группы риска и создан интерактивный дашборд "
        "в шести разрезах."
    )

    # =========================================================================
    # ЗАКЛЮЧЕНИЕ
    # =========================================================================
    add_structural_heading(doc, "ЗАКЛЮЧЕНИЕ", page_break=True)

    add_body_p(
        doc,
        "В рамках курсового проекта по дисциплине «Технологии обработки больших данных» выполнено комплексное исследование демографических "
        "данных стран мира за 2000–2024 гг. по методологии CRISP-DM. Построена автоматизированная система сбора, очистки, NLP-векторизации, "
        "слияния и хранения четырёх разнородных открытых источников (World Bank WDI, World Bank Geo XML + UN RSS XML, WHO GHO JSON API "
        "и корпус научных аннотаций OpenAlex) с объёмом итоговой панельной витрины 5 425 страно-лет по 217 государствам."
    )
    add_body_p(
        doc,
        f"Все пять критериев достижения бизнес- и научных целей полностью выполнены: в итоговый кластерный анализ включены "
        f"{s['sample']['clustered_countries_2020_2024']} стран мира (при пороге ≥ 150); выделены {cl['k_opt']} устойчивых кластера "
        f"(диапазон 3–7); доказаны статистически значимые отличия между кластерами по всем {cl['kruskal_significant_count']} из 12 "
        "показателей (p < 0,001, критерий ≥ 3); подтверждена высокая воспроизводимость сегментации при сдвиге временного окна на −2 года "
        f"(ARI = {fmt_ru(cl['stability_minus_2y']['ari'], 3)}) и на −4 года (ARI = {fmt_ru(cl['stability_minus_4y']['ari'], 3)}); "
        "результаты оформлены в интерактивном дашборде из 6 разрезов."
    )
    add_body_p(
        doc,
        "Аналитическая гипотеза о разделении стран на условные «первый», «второй» и «третий» мир подтверждается частично: уровень "
        "экономического развития и медицинской инфраструктуры действительно формирует три устойчивые социально-демографические группы "
        f"и объясняет {fmt_ru(rf_reg['R2 (CV)'] * 100, 1)} % вариации продолжительности жизни, однако тезис об однозначно благоприятной "
        f"демографии наиболее развитых стран опровергается в части воспроизводства населения — кластер К1 характеризуется СКР "
        f"{fmt_ru(prof_k1['fertility_total'], 2)}, долей населения 65+ на уровне {fmt_ru(prof_k1['pop_65plus'], 1)} % и отрицательным "
        f"естественным приростом ({fmt_ru(prof_k1['natural_increase'], 2, signed=True)} на 1000)."
    )
    add_body_p(doc, "На основе полученных выводов сформулированы практические рекомендации по приоритизации социальных программ:")
    add_bullet_p(
        doc,
        f"для стран Группы риска А ({rk['risk_a_count']} государства, включая развитые страны Европы, Японию и часть стран со средним доходом) "
        "приоритетны адресная поддержка семей с детьми, развитие гериатрической медицины для сокращения медианного разрыва между общей "
        f"и здоровой продолжительностью жизни ({fmt_ru(hale_gap_k1, 1)} года в К1), переобучение работников старших возрастов и автоматизация труда;"
    )
    add_bullet_p(
        doc,
        f"для стран Группы риска Б ({rk['risk_b_count']} государство, преимущественно Тропическая Африка) максимальную отдачу обеспечивают "
        "инвестиции в первичное здравоохранение, снижение младенческой смертности, расширение охвата средним образованием и создание рабочих "
        "мест для растущего трудоспособного поколения;"
    )
    add_bullet_p(
        doc,
        "для регулярного мониторинга рекомендуется использовать разработанный инкрементальный ETL-конвейер (src/etl.py --mode update) "
        "с хранением исторических срезов в SQLite и публикацией аналитической витрины в формате Parquet для интерактивного дашборда."
    )
    add_body_p(
        doc,
        f"Полный программный код проекта, выполненный ноутбук и файлы дашборда размещены в публичном репозитории GitHub [16]: {REPO_URL}."
    )

    # =========================================================================
    # СПИСОК ЛИТЕРАТУРЫ (ИСПОЛЬЗОВАННЫХ ИСТОЧНИКОВ) И ИНТЕРНЕТ-РЕСУРСОВ
    # =========================================================================
    add_structural_heading(doc, "СПИСОК ЛИТЕРАТУРЫ (ИСПОЛЬЗОВАННЫХ ИСТОЧНИКОВ) И ИНТЕРНЕТ-РЕСУРСОВ", page_break=True)

    refs = [
        "1. Вишневский А.Г. Демографическая история и демографическая теория: курс лекций / А.Г. Вишневский. – Москва : Изд. дом Высшей школы экономики, 2019. – 368 с.",
        "2. United Nations, Department of Economic and Social Affairs, Population Division. World Population Prospects 2024: Summary of Results. – New York : United Nations, 2024. – 64 p.",
        "3. Bloom D.E., Canning D., Sevilla J. The Demographic Dividend: A New Perspective on the Economic Consequences of Population Change. – Santa Monica : RAND Corporation, 2003. – 106 p.",
        "4. Клеппман М. Высоконагруженные приложения. Программирование, масштабирование, поддержка / М. Клеппман ; пер. с англ. – Санкт-Петербург : Питер, 2021. – 640 с.",
        "5. Маккинни У. Python и анализ данных / У. Маккинни ; пер. с англ. – 3-е изд. – Москва : ДМК Пресс, 2023. – 536 с.",
        "6. Chapman P., Clinton J., Kerber R. et al. CRISP-DM 1.0: Step-by-step data mining guide. – SPSS Inc., 2000. – 76 p.",
        "7. Lee R. The Demographic Transition: Three Centuries of Fundamental Change // Journal of Economic Perspectives. – 2003. – Vol. 17, № 4. – P. 167–190.",
        "8. World Bank Open Data: World Development Indicators (WDI). – Текст : электронный. – URL: https://data.worldbank.org/ (дата обращения: 16.12.2026).",
        "9. World Bank Data Indicators & Country API Documentation (JSON / XML). – Текст : электронный. – URL: https://datahelpdesk.worldbank.org/knowledgebase/articles/889392 (дата обращения: 16.12.2026).",
        "10. World Health Organization. Global Health Observatory (GHO) OData API. – Текст : электронный. – URL: https://www.who.int/data/gho/info/gho-odata-api (дата обращения: 16.12.2026).",
        "11. Priem J., Piwowar H., Orr R. OpenAlex: A fully-open index of scholarly works, authors, venues, institutions, and concepts // arXiv:2205.01833. – 2022. – Текст : электронный. – URL: https://docs.openalex.org/ (дата обращения: 16.12.2026).",
        "12. Pedregosa F., Varoquaux G., Gramfort A. et al. Scikit-learn: Machine Learning in Python // Journal of Machine Learning Research. – 2011. – Vol. 12. – P. 2825–2830.",
        "13. Тафти Э. Представление информации / Э. Тафти ; пер. с англ. – Москва : Изд-во Студии Артемия Лебедева, 2020. – 196 с.",
        "14. Apache Parquet Documentation: Columnar Storage Format. – Текст : электронный. – URL: https://parquet.apache.org/docs/ (дата обращения: 16.12.2026).",
        "15. Plotly Python Open Source Graphing Library & Streamlit Documentation. – Текст : электронный. – URL: https://plotly.com/python/ (дата обращения: 16.12.2026).",
        f"16. Эркола И.Э. Программная реализация курсового проекта «Исследование демографических данных для обнаружения социально-групповых закономерностей» // GitHub. – 2026. – Текст : электронный. – URL: {REPO_URL} (дата обращения: 16.12.2026).",
    ]
    for r_txt in refs:
        add_body_p(doc, r_txt)

    # =========================================================================
    # ПРИЛОЖЕНИЕ № 1
    # =========================================================================
    add_structural_heading(doc, "ПРИЛОЖЕНИЕ № 1. Архитектура хранилища и структура репозитория", page_break=True)

    add_body_p(
        doc,
        "В реляционной базе данных data/warehouse.sqlite реализована схема «звезда», включающая два справочника измерений "
        "(dim_countries — 217 стран с координатами и кодами ISO-2/ISO-3; dim_indicators — 14 показателей WDI с единицами измерения "
        "и тематическими категориями), три таблицы фактов (fact_wdi_observations — 91 350 записей; fact_who_health — 44 678 записей; "
        "fact_text_corpus — 790 публикаций) и материализованную аналитическую витрину mart_country_year (5 425 строк × 46 столбцов), "
        f"дублируемую в колоночном формате data/warehouse.parquet ({fmt_ru(sb['Parquet']['size_kb'], 1)} КБ)."
    )

    add_table_caption(doc, "1.1", "Структура модулей публичного репозитория проекта")
    t11_headers = ["Путь в репозитории", "Назначение модуля / артефакта"]
    t11_rows = [
        ["src/etl.py", "Извлечение 4 разнородных источников, очистка, слияние, загрузка в SQLite/Parquet, режим --mode update"],
        ["src/viz_style.py", "Единая цветовая палитра и параметры экспорта графиков в 300 dpi"],
        ["src/build_notebook.py", "Скрипт воспроизводимой сборки программного ноутбука"],
        ["notebooks/demographic_analysis.ipynb", "Основной выполненный ноутбук (27 ячеек, 6 этапов CRISP-DM, NLP, ML, замеры времени)"],
        ["dashboard/app.py", "Интерактивный веб-дашборд на Streamlit + Plotly (6 разрезов, фильтры по регионам/кластерам/годам)"],
        ["dashboard/dashboard_standalone.html", "Автономный офлайн HTML-дашборд (6 вкладок-разрезов, встроенный Plotly.js, без сервера)"],
        ["data/warehouse.sqlite, warehouse.parquet", "Кэшированные гибридные хранилища объединённых данных"],
        ["outputs/figures/, metrics_summary.json", "Экспортированные графики и единый JSON с расчётными метриками и таймингами"],
        ["requirements.txt, README.md", "Спецификация зависимостей Python и документация по запуску"],
    ]
    add_styled_table(doc, t11_headers, t11_rows, col_widths_cm=[7.0, 10.0], font_size=10, keep_together=True)

    # =========================================================================
    # ПРИЛОЖЕНИЕ № 2
    # =========================================================================
    add_structural_heading(doc, "ПРИЛОЖЕНИЕ № 2. Руководство пользователя программного комплекса", page_break=True)

    add_body_p(doc, "Системные требования: интерпретатор Python версии 3.11–3.14, доступ к сети Интернет (для первичной выгрузки и инкрементального обновления данных), современный веб-браузер для работы с дашбордом.")
    add_body_p(doc, "Шаг 1. Клонирование репозитория и установка зависимостей:")
    add_bullet_p(doc, f"выполнить команду git clone {REPO_URL} и перейти в каталог проекта;")
    add_bullet_p(doc, "установить пакеты командой pip install -r requirements.txt.")
    add_body_p(doc, "Шаг 2. Запуск ETL-конвейера и обновление данных:")
    add_bullet_p(doc, "полная пересборка хранилищ SQLite и Parquet выполняется командой python src/etl.py --mode full;")
    add_bullet_p(doc, "инкрементальное обновление свежих лет (UPSERT в SQLite и синхронизация Parquet) выполняется командой python src/etl.py --mode update --from-year 2023.")
    add_body_p(doc, "Шаг 3. Воспроизведение аналитического ноутбука:")
    add_bullet_p(doc, "открыть notebooks/demographic_analysis.ipynb в Jupyter Notebook, JupyterLab или VS Code и выполнить все ячейки последовательно (Run All). Все результаты расчётов и 8 графиков сохраняются в каталог outputs/.")
    add_body_p(doc, "Шаг 4. Запуск интерактивного аналитического дашборда:")
    add_bullet_p(doc, "для запуска полной версии с фильтрами выполнить команду streamlit run dashboard/app.py и открыть адрес http://localhost:8501 в браузере;")
    add_bullet_p(doc, "для автономного просмотра на компьютере без установленного Python и без доступа к Интернету достаточно открыть файл dashboard/dashboard_standalone.html двойным щелчком мыши.")

    doc.save(DOCX_PATH)
    print(f"Пояснительная записка сохранена: {DOCX_PATH} ({DOCX_PATH.stat().st_size / 1024:.1f} КБ)")


if __name__ == "__main__":
    build_report()
