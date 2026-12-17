"""
Генератор схемы ETL-конвейера и гибридной архитектуры хранения (`outputs/figures/fig00_etl_architecture.png`).
Стиль и цветовая палитра синхронизированы с `src/viz_style.py`.
"""

from __future__ import annotations

from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

PROJECT_DIR = Path(__file__).resolve().parent.parent
OUT_PATH = PROJECT_DIR / "outputs" / "figures" / "fig00_etl_architecture.png"

NAVY = "#1B365D"
BLUE = "#2E6B9E"
TEAL = "#2A9D8F"
AMBER = "#E09F3E"
CORAL = "#D95F43"
SLATE = "#334155"
LIGHT_BG = "#F8FAFC"


def draw_box(ax, x, y, w, h, title, body, edge_color, fill_color="#FFFFFF", header_bg=None, title_size=9.5, body_size=8.0):
    box = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.012,rounding_size=0.018",
        linewidth=1.5, edgecolor=edge_color, facecolor=fill_color, zorder=3,
    )
    ax.add_patch(box)
    if header_bg:
        hdr_h = min(0.068, h * 0.34)
        hdr = FancyBboxPatch(
            (x, y + h - hdr_h), w, hdr_h,
            boxstyle="round,pad=0.012,rounding_size=0.018",
            linewidth=0, facecolor=header_bg, zorder=4,
        )
        ax.add_patch(hdr)
        ax.text(
            x + w / 2, y + h - hdr_h / 2, title,
            ha="center", va="center", fontsize=title_size, fontweight="bold", color="white", zorder=5,
        )
        ax.text(
            x + w / 2, y + (h - hdr_h) / 2, body,
            ha="center", va="center", fontsize=body_size, color="#0F172A", linespacing=1.32, zorder=5,
        )
    else:
        ax.text(
            x + w / 2, y + h * 0.68, title,
            ha="center", va="center", fontsize=title_size, fontweight="bold", color=edge_color, zorder=5,
        )
        ax.text(
            x + w / 2, y + h * 0.30, body,
            ha="center", va="center", fontsize=body_size, color="#1E293B", linespacing=1.28, zorder=5,
        )


def draw_arrow(ax, x1, y1, x2, y2, color=SLATE, lw=1.6, rad=0.0, ls="-"):
    arr = FancyArrowPatch(
        (x1, y1), (x2, y2),
        arrowstyle="-|>,head_length=6.5,head_width=4.0",
        connectionstyle=f"arc3,rad={rad}",
        color=color, linewidth=lw, linestyle=ls, zorder=6,
    )
    ax.add_patch(arr)


def main() -> None:
    plt.rcParams["font.family"] = "DejaVu Sans"
    fig, ax = plt.subplots(figsize=(13.6, 6.4), dpi=300)
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    # Заголовок схемы
    ax.text(
        0.5, 0.965,
        "Схема ETL-конвейера (src/etl.py) и гибридной двухслойной архитектуры хранения данных",
        ha="center", va="center", fontsize=12.5, fontweight="bold", color=NAVY,
    )

    # Полосы этапов (фоновые контейнеры)
    stages = [
        (0.012, 0.05, 0.245, 0.86, "1. EXTRACT (извлечение, 97,5 с)", "#EEF2F7", NAVY),
        (0.285, 0.05, 0.255, 0.86, "2. TRANSFORM (очистка и NLP, 0,4 с)", "#EDF7F5", TEAL),
        (0.568, 0.05, 0.220, 0.86, "3. LOAD (хранилище)", "#FEF7EC", AMBER),
        (0.816, 0.05, 0.172, 0.86, "4. АНАЛИТИКА И BI", "#F3F4F6", BLUE),
    ]
    for sx, sy, sw, sh, stitle, sbg, scol in stages:
        bg = FancyBboxPatch(
            (sx, sy), sw, sh,
            boxstyle="round,pad=0.008,rounding_size=0.02",
            linewidth=1.2, edgecolor=scol, facecolor=sbg, linestyle="--", alpha=0.85, zorder=1,
        )
        ax.add_patch(bg)
        ax.text(sx + sw / 2, sy + sh - 0.028, stitle, ha="center", va="center", fontsize=9.0, fontweight="bold", color=scol, zorder=2)

    # --- Колонка 1: 4 источника ---
    draw_box(
        ax, 0.026, 0.695, 0.217, 0.145,
        "World Bank WDI (Реляц.)",
        "14 показателей, 2000–2024\n91 350 записей (261 код × 14 × 25)\nJSON API → CSV/SQLite (63,1 с)",
        NAVY, header_bg=NAVY, title_size=8.6, body_size=7.4,
    )
    draw_box(
        ax, 0.026, 0.505, 0.217, 0.145,
        "WB Geo XML + UN RSS XML",
        "217 стран и территорий (отсев\n44 агрегатов), ISO-2 ↔ ISO-3,\nкоординаты, доход ВБ + 30 нов. (2,8 с)",
        BLUE, header_bg=BLUE, title_size=8.6, body_size=7.4,
    )
    draw_box(
        ax, 0.026, 0.315, 0.217, 0.145,
        "WHO GHO OData (JSON API)",
        "4 показателя ВОЗ, 2000–2023\n44 678 записей (HALE, млад. см.,\nврачи, НИЗ, пол) (8,9 с)",
        TEAL, header_bg=TEAL, title_size=8.6, body_size=7.4,
    )
    draw_box(
        ax, 0.026, 0.125, 0.217, 0.145,
        "OpenAlex API (+ GDELT)",
        "790 научных публикаций (2015–2024)\n85 стран (мост ISO-2 → ISO-3)\nаннотации, цитирования (22,8 с)",
        CORAL, header_bg=CORAL, title_size=8.6, body_size=7.4,
    )

    # --- Колонка 2: Transform ---
    draw_box(
        ax, 0.300, 0.640, 0.225, 0.200,
        "Интеграция и отсев агрегатов",
        "• Pivot WDI (country_code × year)\n• INNER JOIN с WB XML (217 × 25)\n• LEFT JOIN с WHO GHO (ISO-3 × year)\n• Итог: 5 425 строк × 46 столбцов",
        TEAL, header_bg=TEAL, title_size=8.6, body_size=7.5,
    )
    draw_box(
        ax, 0.300, 0.385, 0.225, 0.205,
        "Очистка и генерация признаков",
        "• Интерполяция внутри ряда (≤ 3 лет)\n• log10(ВВП ППС), естеств. прирост\n• Коэфф. нагрузки, индекс старения\n• Годы с утратой здоровья (ОПЖ−HALE)",
        TEAL, header_bg=TEAL, title_size=8.6, body_size=7.5,
    )
    draw_box(
        ax, 0.300, 0.125, 0.225, 0.210,
        "Обработка текстов (NLP)",
        "• Очистка и токенизация ([a-z]+)\n• Лексическая тональность [−1; +1]\n• TF-IDF (790 × 1200, 1–2-граммы)\n• NMF-тематизация (5 тем) + агрегаты",
        CORAL, header_bg=CORAL, title_size=8.6, body_size=7.5,
    )

    # --- Колонка 3: Load ---
    draw_box(
        ax, 0.583, 0.555, 0.190, 0.285,
        "SQLite (схема «звезда»)",
        "warehouse.sqlite (15,1 МБ)\n• dim_countries (217)\n• dim_indicators (14)\n• fact_wdi / who / text\n• mart_country_year\nИндексы (country_code, year)\nЧтение: 46,1 мс",
        NAVY, header_bg=NAVY, title_size=8.4, body_size=7.3,
    )
    draw_box(
        ax, 0.583, 0.295, 0.190, 0.210,
        "Apache Parquet (Snappy)",
        "warehouse.parquet (899,9 КБ)\nКолоночный аналитический слой\nКомпактнее CSV в 2,6 раза\nЧтение: 3,9 мс (средн. 5 прог.)",
        TEAL, header_bg=TEAL, title_size=8.4, body_size=7.4,
    )
    draw_box(
        ax, 0.583, 0.095, 0.190, 0.155,
        "Инкрементальный режим",
        "--mode update --from-year 2023\nТранзакционный DELETE+INSERT\nпо годам в SQLite +\nсинхронизация Parquet",
        AMBER, fill_color="#FFFBEB", title_size=8.3, body_size=7.2,
    )

    # --- Колонка 4: Analytics & BI ---
    draw_box(
        ax, 0.829, 0.600, 0.146, 0.240,
        "Jupyter Notebook",
        "CRISP-DM (6 этапов)\nK-Means (n=207, k=3)\nPCA, χ² / V Крамера\nКрускал–Уоллис\nML: Риск А и ОПЖ",
        BLUE, header_bg=BLUE, title_size=8.4, body_size=7.4,
    )
    draw_box(
        ax, 0.829, 0.340, 0.146, 0.210,
        "Дашборд (6 разрезов)",
        "Streamlit (app.py)\nи автономный\nHTML-дашборд\n(Plotly.js + TopoJSON\n100 % офлайн)",
        NAVY, header_bg=NAVY, title_size=8.4, body_size=7.4,
    )
    draw_box(
        ax, 0.829, 0.110, 0.146, 0.180,
        "Артефакты отчёта",
        "metrics_summary.json\netl_timings.json\nГрафики 300 dpi\nЗаписка DOCX/PDF",
        SLATE, header_bg=SLATE, title_size=8.4, body_size=7.4,
    )

    # Стрелки: Extract -> Transform
    draw_arrow(ax, 0.243, 0.768, 0.299, 0.768, NAVY)
    draw_arrow(ax, 0.243, 0.578, 0.299, 0.715, BLUE)
    draw_arrow(ax, 0.243, 0.388, 0.299, 0.675, TEAL)
    draw_arrow(ax, 0.243, 0.198, 0.299, 0.220, CORAL)

    # Внутри Transform
    draw_arrow(ax, 0.412, 0.638, 0.412, 0.592, TEAL)
    draw_arrow(ax, 0.412, 0.337, 0.412, 0.383, CORAL)

    # Transform -> Load
    draw_arrow(ax, 0.537, 0.720, 0.572, 0.700, NAVY)
    draw_arrow(ax, 0.537, 0.485, 0.572, 0.410, TEAL)
    draw_arrow(ax, 0.537, 0.215, 0.572, 0.600, CORAL, rad=-0.08)

    # Инкрементальное обновление <-> SQLite / Parquet
    draw_arrow(ax, 0.678, 0.252, 0.678, 0.293, AMBER)
    draw_arrow(ax, 0.640, 0.553, 0.640, 0.507, SLATE, ls="--")

    # Load -> Analytics
    draw_arrow(ax, 0.773, 0.430, 0.828, 0.710, BLUE)
    draw_arrow(ax, 0.773, 0.400, 0.828, 0.445, NAVY)
    draw_arrow(ax, 0.773, 0.660, 0.828, 0.730, SLATE, ls="--")
    draw_arrow(ax, 0.902, 0.598, 0.902, 0.552, BLUE)
    draw_arrow(ax, 0.902, 0.338, 0.902, 0.292, SLATE)

    plt.tight_layout(pad=0.2)
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(OUT_PATH, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"Схема ETL сохранена: {OUT_PATH} ({OUT_PATH.stat().st_size / 1024:.1f} КБ)")


if __name__ == "__main__":
    main()
