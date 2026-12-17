"""
Единый визуальный стиль для графиков ноутбука, пояснительной записки,
интерактивного дашборда и презентации.
"""

from __future__ import annotations

import matplotlib as mpl
import matplotlib.pyplot as plt

# Цветовая палитра (сдержанная академическая / аналитическая)
PALETTE = {
    "navy":   "#1B365D",
    "blue":   "#2E6B9E",
    "teal":   "#2A9D8F",
    "amber":  "#E9A825",
    "coral":  "#D95F43",
    "purple": "#6C5B7B",
    "gray":   "#6B7280",
    "light":  "#E5E7EB",
}

CLUSTER_COLORS = [
    "#1B365D",  # Кластер 0
    "#2A9D8F",  # Кластер 1
    "#E9A825",  # Кластер 2
    "#D95F43",  # Кластер 3
    "#6C5B7B",  # Кластер 4
    "#3B82F6",  # Кластер 5
]


def apply_matplotlib_style() -> None:
    """Настраивает matplotlib для аккуратных графиков 300 dpi с кириллицей."""
    plt.rcParams.update({
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "axes.edgecolor": "#CBD5E1",
        "axes.grid": True,
        "grid.color": "#E2E8F0",
        "grid.linestyle": "--",
        "grid.linewidth": 0.7,
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "axes.titlesize": 12,
        "axes.titleweight": "bold",
        "axes.labelsize": 10,
        "legend.frameon": True,
        "legend.facecolor": "white",
        "legend.edgecolor": "#CBD5E1",
        "savefig.dpi": 300,
        "savefig.bbox": "tight",
    })
    mpl.rcParams["axes.unicode_minus"] = False
