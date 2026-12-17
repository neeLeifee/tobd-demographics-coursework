"""
ETL-конвейер для курсового проекта по дисциплине «Технологии обработки больших данных».
Тема: «Исследование демографических данных для обнаружения социально-групповых закономерностей».

Источники данных (4 разнородных типа):
1. Реляционный набор (World Bank WDI -> таблицы Countries / Indicators / Observations -> SQLite + CSV + Parquet)
2. Иерархический набор в XML (World Bank Country & Geo Metadata XML + UN News RSS XML)
3. Независимый JSON API (WHO Global Health Observatory OData API: HALE, младенческая смертность, врачи, НИЗ)
4. Неструктурированные текстовые данные (OpenAlex научные аннотации по демографии + GDELT DOC 2.0 новости)

Поддерживает полную загрузку (--mode full) и инкрементальное обновление (--mode update).
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import re
import sqlite3
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import requests

# Пути проекта
PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
PROC_DIR = DATA_DIR / "processed"
OUT_DIR = PROJECT_DIR / "outputs"

for _d in (RAW_DIR, PROC_DIR, OUT_DIR):
    _d.mkdir(parents=True, exist_ok=True)

HEADERS = {"User-Agent": "FinU-TOBD-CourseProject/1.0 (demographic-study)"}
WB_BASE = "https://api.worldbank.org/v2"
WHO_BASE = "https://ghoapi.azureedge.net/api"
OPENALEX_URL = "https://api.openalex.org/works"
GDELT_URL = "https://api.gdeltproject.org/api/v2/doc/doc"
UN_RSS_URL = "https://news.un.org/feed/subscribe/en/news/topic/economic-development/feed/rss.xml"

START_YEAR, END_YEAR = 2000, 2024
TIMEOUT = 40

# 14 показателей World Bank WDI
WB_INDICATORS: dict[str, tuple[str, str, str, str]] = {
    # code: (short_name, ru_name, unit, topic)
    "SP.POP.TOTL":       ("population_total",   "Численность населения",                     "чел.",                 "Демография"),
    "SP.POP.GROW":       ("pop_growth_pct",     "Годовой прирост населения",                 "% в год",              "Демография"),
    "SP.DYN.CBRT.IN":    ("birth_rate",         "Общий коэффициент рождаемости",             "на 1000 чел.",         "Демография"),
    "SP.DYN.CDRT.IN":    ("death_rate",         "Общий коэффициент смертности",              "на 1000 чел.",         "Демография"),
    "SP.DYN.TFRT.IN":    ("fertility_total",    "Суммарный коэффициент рождаемости (СКР)",   "рожд./женщину",        "Демография"),
    "SP.DYN.LE00.IN":    ("life_expectancy",    "Ожидаемая продолжительность жизни",         "лет",                  "Здоровье"),
    "SP.URB.TOTL.IN.ZS": ("urban_share",        "Доля городского населения",                 "% населения",          "Урбанизация"),
    "SP.POP.65UP.TO.ZS": ("pop_65plus",         "Доля населения 65+",                        "% населения",          "Возрастная структура"),
    "SP.POP.0014.TO.ZS": ("pop_0_14",           "Доля населения 0–14",                       "% населения",          "Возрастная структура"),
    "SP.POP.1564.TO.ZS": ("pop_15_64",          "Доля населения 15–64",                      "% населения",          "Возрастная структура"),
    "NY.GDP.PCAP.PP.KD": ("gdp_per_capita_ppp", "ВВП на душу населения по ППС",              "пост. межд. долл.",    "Экономика"),
    "SL.UEM.TOTL.ZS":    ("unemployment",       "Уровень безработицы",                       "% раб. силы",          "Занятость"),
    "SE.SEC.ENRR":       ("secondary_enroll",   "Охват средним образованием",                "%",                    "Образование"),
    "SH.XPD.CHEX.PP.CD": ("health_exp_pc",      "Расходы на здравоохранение на душу (ППС)",  "межд. долл.",          "Здоровье"),
}

# 4 независимых показателя WHO GHO OData JSON API
WHO_INDICATORS: dict[str, tuple[str, str, str]] = {
    "WHOSIS_000002":  ("who_hale",             "Ожидаемая продолжительность здоровой жизни (HALE)", "лет"),
    "MDG_0000000001": ("who_infant_mortality", "Младенческая смертность",                           "на 1000 живорождений"),
    "HWF_0001":       ("who_doctors_10k",      "Обеспеченность врачами",                            "на 10 000 чел."),
    "NCDMORT3070":    ("who_ncd_mortality",    "Преждевременная смертность от НИЗ (30–70 лет)",     "%"),
}


def _get_with_retry(url: str, params: dict | None = None, timeout: int = TIMEOUT, retries: int = 3) -> requests.Response:
    last_err: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            r = requests.get(url, params=params, headers=HEADERS, timeout=timeout)
            if r.status_code == 429 and attempt < retries:
                time.sleep(6 * attempt)
                continue
            r.raise_for_status()
            return r
        except Exception as exc:
            last_err = exc
            if attempt < retries:
                time.sleep(2 * attempt)
    raise RuntimeError(f"Failed GET {url}: {last_err}")


# =============================================================================
# ИСТОЧНИК 2 (XML): World Bank Countries Geo-Metadata XML + UN News RSS XML
# =============================================================================
def extract_wb_countries_xml() -> tuple[pd.DataFrame, float]:
    """Извлекает иерархический XML-справочник стран ВБ (ISO-3, ISO-2, регионы, координаты)."""
    t0 = time.perf_counter()
    ns = {"wb": "http://www.worldbank.org"}
    records: list[dict[str, Any]] = []
    raw_xml_pages: list[str] = []

    for page in range(1, 5):
        r = _get_with_retry(
            f"{WB_BASE}/country",
            params={"format": "xml", "per_page": 100, "page": page},
            timeout=30,
        )
        raw_xml_pages.append(r.text)
        root = ET.fromstring(r.content)
        total_pages = int(root.attrib.get("pages", "1"))
        for node in root.findall("wb:country", ns):
            reg = node.find("wb:region", ns)
            adm = node.find("wb:adminregion", ns)
            inc = node.find("wb:incomeLevel", ns)
            lnd = node.find("wb:lendingType", ns)
            records.append({
                "country_code": node.attrib.get("id"),
                "iso2_code": (node.findtext("wb:iso2Code", "", ns) or "").strip(),
                "country_name": (node.findtext("wb:name", "", ns) or "").strip(),
                "region_code": reg.attrib.get("id") if reg is not None else None,
                "region": (reg.text or "").strip() if reg is not None else None,
                "admin_region": (adm.text or "").strip() if adm is not None else None,
                "income_code": inc.attrib.get("id") if inc is not None else None,
                "income_level": (inc.text or "").strip() if inc is not None else None,
                "lending_type": (lnd.text or "").strip() if lnd is not None else None,
                "capital_city": (node.findtext("wb:capitalCity", "", ns) or "").strip(),
                "longitude": pd.to_numeric(node.findtext("wb:longitude", None, ns), errors="coerce"),
                "latitude": pd.to_numeric(node.findtext("wb:latitude", None, ns), errors="coerce"),
            })
        if page >= total_pages:
            break

    # Сохраняем сырой XML (первая страница + объединённый XML)
    (RAW_DIR / "wb_countries_page1.xml").write_text(raw_xml_pages[0], encoding="utf-8")

    df = pd.DataFrame(records)
    # Исключаем агрегаты (World, EU, региональные и доходные группы)
    df = df[df["region"] != "Aggregates"].dropna(subset=["country_code"]).copy()
    df["abs_latitude"] = df["latitude"].abs()
    df["hemisphere"] = np.where(df["latitude"].isna(), "Unknown", np.where(df["latitude"] >= 0, "Northern", "Southern"))
    df = df.reset_index(drop=True)
    dt = time.perf_counter() - t0
    return df, dt


def extract_un_rss_xml() -> tuple[pd.DataFrame, float]:
    """Дополнительный независимый XML-источник: лента новостей ООН (экономическое и социальное развитие)."""
    t0 = time.perf_counter()
    try:
        r = _get_with_retry(UN_RSS_URL, timeout=20, retries=2)
        (RAW_DIR / "un_news_rss.xml").write_text(r.text, encoding="utf-8")
        root = ET.fromstring(r.content)
        rows = []
        for item in root.findall(".//item"):
            title = (item.findtext("title") or "").strip()
            desc = re.sub(r"<[^>]+>", " ", item.findtext("description") or "").strip()
            pub = (item.findtext("pubDate") or "").strip()
            link = (item.findtext("link") or "").strip()
            rows.append({
                "source_type": "UN_RSS_XML",
                "title": title,
                "text": f"{title}. {desc}".strip(),
                "pub_date": pub,
                "url": link,
                "word_count": len(f"{title} {desc}".split()),
            })
        df = pd.DataFrame(rows)
    except Exception as exc:
        print(f"[WARN] UN RSS XML skipped: {exc}")
        df = pd.DataFrame(columns=["source_type", "title", "text", "pub_date", "url", "word_count"])
    dt = time.perf_counter() - t0
    return df, dt


# =============================================================================
# ИСТОЧНИК 1 (Реляционный WDI): Observations + Indicators + Countries (Star Schema)
# =============================================================================
def extract_wb_observations(start_year: int = START_YEAR, end_year: int = END_YEAR) -> tuple[pd.DataFrame, pd.DataFrame, float]:
    """Извлекает 14 демографических и экономических показателей World Bank WDI (параллельно)."""
    t0 = time.perf_counter()
    indicators_df = pd.DataFrame(
        [(code, short, ru, unit, topic) for code, (short, ru, unit, topic) in WB_INDICATORS.items()],
        columns=["indicator_code", "short_name", "indicator_name", "unit", "topic"],
    )

    def _fetch_one(code: str) -> pd.DataFrame:
        all_rows: list[dict[str, Any]] = []
        page = 1
        while True:
            r = _get_with_retry(
                f"{WB_BASE}/country/all/indicator/{code}",
                params={"format": "json", "per_page": 5000, "page": page, "date": f"{start_year}:{end_year}"},
                timeout=25,
                retries=3,
            )
            payload = r.json()
            if not isinstance(payload, list) or len(payload) < 2 or payload[1] is None:
                break
            meta, rows = payload[0], payload[1]
            all_rows.extend(rows)
            if page >= int(meta.get("pages", 1)):
                break
            page += 1
        print(f"      WDI {code}: {len(all_rows)} rows", flush=True)
        return pd.DataFrame([
            {
                "country_code": row.get("countryiso3code"),
                "indicator_code": code,
                "year": pd.to_numeric(row.get("date"), errors="coerce"),
                "value": pd.to_numeric(row.get("value"), errors="coerce"),
            }
            for row in all_rows
        ])

    frames: list[pd.DataFrame] = []
    with ThreadPoolExecutor(max_workers=5) as ex:
        futs = {ex.submit(_fetch_one, code): code for code in WB_INDICATORS}
        for fut in as_completed(futs):
            df_part = fut.result()
            if not df_part.empty:
                frames.append(df_part)

    obs = pd.concat(frames, ignore_index=True)
    obs = obs.dropna(subset=["country_code", "year"])
    obs = obs[obs["country_code"].str.len() == 3].copy()
    obs["year"] = obs["year"].astype(int)

    # Сохраняем сырые CSV реляционной схемы
    obs.to_csv(RAW_DIR / "wdi_observations.csv", index=False)
    indicators_df.to_csv(RAW_DIR / "wdi_indicators.csv", index=False)

    dt = time.perf_counter() - t0
    return obs, indicators_df, dt


# =============================================================================
# ИСТОЧНИК 3 (Независимый JSON API): WHO Global Health Observatory OData API
# =============================================================================
def extract_who_gho_json(start_year: int = START_YEAR, end_year: int = END_YEAR) -> tuple[pd.DataFrame, pd.DataFrame, float]:
    """Извлекает независимые показатели здравоохранения и смертности из WHO GHO JSON API."""
    t0 = time.perf_counter()
    raw_frames: list[pd.DataFrame] = []

    for code, (short_name, ru_name, unit) in WHO_INDICATORS.items():
        r = _get_with_retry(
            f"{WHO_BASE}/{code}",
            params={"$filter": f"SpatialDimType eq 'COUNTRY' and TimeDim ge {start_year} and TimeDim le {end_year}"},
            timeout=45,
        )
        data = r.json()
        rows = data.get("value", [])
        if code == "WHOSIS_000002":
            (RAW_DIR / "who_hale_sample.json").write_text(
                json.dumps(rows[:50], ensure_ascii=False, indent=2), encoding="utf-8"
            )
        if not rows:
            continue
        df_ind = pd.DataFrame([
            {
                "country_code": rec.get("SpatialDim"),
                "who_region": rec.get("ParentLocation"),
                "year": pd.to_numeric(rec.get("TimeDim"), errors="coerce"),
                "sex": rec.get("Dim1") or "ALL",
                "indicator_code": code,
                "short_name": short_name,
                "value": pd.to_numeric(rec.get("NumericValue"), errors="coerce"),
                "low": pd.to_numeric(rec.get("Low"), errors="coerce"),
                "high": pd.to_numeric(rec.get("High"), errors="coerce"),
            }
            for rec in rows
        ])
        raw_frames.append(df_ind)

    who_long = pd.concat(raw_frames, ignore_index=True)
    who_long = who_long.dropna(subset=["country_code", "year", "value"]).copy()
    who_long["year"] = who_long["year"].astype(int)
    who_long.to_csv(RAW_DIR / "who_gho_long.csv", index=False)

    # Агрегируем на уровень (country_code, year):
    # - общие значения (SEX_BTSX или ALL)
    # - плюс гендерный разрыв HALE (женщины - мужчины)
    both_mask = who_long["sex"].isin(["SEX_BTSX", "ALL", "BTSX"])
    who_both = (
        who_long[both_mask]
        .pivot_table(index=["country_code", "year"], columns="short_name", values="value", aggfunc="mean")
        .reset_index()
    )
    # Регион ВОЗ по стране
    who_reg = (
        who_long.dropna(subset=["who_region"])
        .groupby("country_code")["who_region"]
        .agg(lambda s: s.mode().iat[0] if not s.mode().empty else s.iloc[0])
        .reset_index()
    )

    # Гендерный разрыв HALE
    hale_sex = who_long[(who_long["short_name"] == "who_hale") & (who_long["sex"].isin(["SEX_FMLE", "SEX_MLE"]))]
    if not hale_sex.empty:
        hale_piv = hale_sex.pivot_table(index=["country_code", "year"], columns="sex", values="value", aggfunc="mean").reset_index()
        if {"SEX_FMLE", "SEX_MLE"}.issubset(hale_piv.columns):
            hale_piv["who_hale_gender_gap"] = hale_piv["SEX_FMLE"] - hale_piv["SEX_MLE"]
            who_both = who_both.merge(hale_piv[["country_code", "year", "who_hale_gender_gap"]], on=["country_code", "year"], how="left")

    who_wide = who_both.merge(who_reg, on="country_code", how="left")
    dt = time.perf_counter() - t0
    return who_long, who_wide, dt


# =============================================================================
# ИСТОЧНИК 4 (Неструктурированные тексты): OpenAlex Abstracts + GDELT News
# =============================================================================
def _reconstruct_abstract(inv_idx: dict[str, list[int]] | None) -> str:
    if not isinstance(inv_idx, dict) or not inv_idx:
        return ""
    pos_word: list[tuple[int, str]] = []
    for word, positions in inv_idx.items():
        for p in positions:
            pos_word.append((p, word))
    pos_word.sort(key=lambda x: x[0])
    return " ".join(w for _, w in pos_word)


def extract_unstructured_texts(iso2_to_iso3: dict[str, str]) -> tuple[pd.DataFrame, float]:
    """
    Извлекает корпус неструктурированных текстов по демографической проблематике:
    - OpenAlex: ~600 научных публикаций с полными аннотациями, годами (2015-2024), странами авторов и цитируемостью.
    - GDELT DOC 2.0: новостные заголовки мировых СМИ (при доступности API без 429).
    """
    t0 = time.perf_counter()
    queries = [
        ("aging_depopulation", "population aging depopulation demographic transition"),
        ("fertility_decline", "fertility rate decline birth rate demographic policy"),
        ("mortality_health", "life expectancy infant mortality demographic socioeconomic"),
        ("migration_urban", "international migration urbanization demographic growth"),
    ]

    records: list[dict[str, Any]] = []
    seen_ids: set[str] = set()

    for topic_tag, q in queries:
        for page in (1, 2):
            r = _get_with_retry(
                OPENALEX_URL,
                params={
                    "search": q,
                    "filter": "publication_year:2015-2024,has_abstract:true,language:en",
                    "per-page": 100,
                    "page": page,
                    "select": "id,title,publication_year,cited_by_count,type,open_access,abstract_inverted_index,authorships,concepts",
                },
                timeout=30,
            )
            results = r.json().get("results", [])
            for w in results:
                wid = w.get("id")
                if not wid or wid in seen_ids:
                    continue
                seen_ids.add(wid)
                title = (w.get("title") or "").strip()
                abstract = _reconstruct_abstract(w.get("abstract_inverted_index"))
                full_text = f"{title}. {abstract}".strip()

                # Извлекаем страны авторов (ISO-2 -> ISO-3 через XML-справочник)
                iso2_codes: list[str] = []
                for auth in (w.get("authorships") or []):
                    for cc in (auth.get("countries") or []):
                        if cc:
                            iso2_codes.append(cc.upper())
                primary_iso2 = iso2_codes[0] if iso2_codes else None
                primary_iso3 = iso2_to_iso3.get(primary_iso2) if primary_iso2 else None

                top_concepts = ", ".join(
                    c.get("display_name", "") for c in (w.get("concepts") or [])[:4] if c.get("display_name")
                )
                records.append({
                    "doc_id": wid.split("/")[-1],
                    "source": "OpenAlex",
                    "query_topic": topic_tag,
                    "year": w.get("publication_year"),
                    "country_iso2": primary_iso2,
                    "country_code": primary_iso3,
                    "doc_type": w.get("type") or "article",
                    "is_open_access": int(bool((w.get("open_access") or {}).get("is_oa"))),
                    "cited_by_count": int(w.get("cited_by_count") or 0),
                    "concepts": top_concepts,
                    "title": title,
                    "text": full_text,
                    "word_count": len(full_text.split()),
                })

    # Дополняем свежими новостями GDELT (1 аккуратный запрос с защитой от 429)
    try:
        r_g = requests.get(
            GDELT_URL,
            params={
                "query": '(demography OR fertility OR "birth rate" OR "aging population" OR depopulation) sourcelang:english',
                "mode": "artlist",
                "format": "json",
                "maxrecords": 150,
            },
            headers=HEADERS,
            timeout=12,
        )
        if r_g.status_code == 200:
            g_articles = r_g.json().get("articles", [])
            for idx, art in enumerate(g_articles):
                title = (art.get("title") or "").strip()
                if not title:
                    continue
                seendate = str(art.get("seendate") or "")
                yr = int(seendate[:4]) if len(seendate) >= 4 and seendate[:4].isdigit() else 2024
                records.append({
                    "doc_id": f"GDELT_{idx:04d}",
                    "source": "GDELT_News",
                    "query_topic": "news_demography",
                    "year": yr,
                    "country_iso2": None,
                    "country_code": None,
                    "doc_type": "news",
                    "is_open_access": 1,
                    "cited_by_count": 0,
                    "concepts": art.get("domain") or "",
                    "title": title,
                    "text": title,
                    "word_count": len(title.split()),
                })
        else:
            print(f"[INFO] GDELT HTTP {r_g.status_code} — OpenAlex covers unstructured text.", flush=True)
    except Exception as exc:
        print(f"[INFO] GDELT skipped due to rate limit/network ({exc}); OpenAlex corpus covers unstructured text.", flush=True)

    text_df = pd.DataFrame(records)
    text_df.to_json(RAW_DIR / "text_corpus_raw.json", orient="records", force_ascii=False, indent=2)
    text_df.to_csv(RAW_DIR / "text_corpus_raw.csv", index=False)
    dt = time.perf_counter() - t0
    return text_df, dt


# =============================================================================
# ОЧИСТКА, ПРИЗНАКИ И СЛИЯНИЕ (TRANSFORM)
# =============================================================================
def build_integrated_warehouse(
    countries_df: pd.DataFrame,
    indicators_df: pd.DataFrame,
    obs_df: pd.DataFrame,
    who_wide: pd.DataFrame,
    text_df: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    """Преобразует, очищает и объединяет все 4 источника в единую аналитическую витрину."""
    t0 = time.perf_counter()

    # 1. Преобразование WDI из длинного формата в широкий (country_code x year)
    rename_map = {code: meta[0] for code, meta in WB_INDICATORS.items()}
    wdi_wide = (
        obs_df.pivot_table(index=["country_code", "year"], columns="indicator_code", values="value", aggfunc="first")
        .reset_index()
        .rename_axis(None, axis=1)
        .rename(columns=rename_map)
    )

    # 2. Inner-join с XML-справочником стран (гарантированно исключает агрегаты!)
    panel = wdi_wide.merge(
        countries_df[[
            "country_code", "iso2_code", "country_name", "region", "income_level",
            "lending_type", "capital_city", "longitude", "latitude", "abs_latitude", "hemisphere",
        ]],
        on="country_code",
        how="inner",
    )

    # 3. Left-join с независимыми показателями WHO GHO (JSON API)
    panel = panel.merge(who_wide, on=["country_code", "year"], how="left")
    # Если who_region отсутствует для какого-то года, протянем по стране
    if "who_region" in panel.columns:
        reg_map = who_wide.dropna(subset=["who_region"]).drop_duplicates("country_code").set_index("country_code")["who_region"]
        panel["who_region"] = panel["country_code"].map(reg_map).fillna("Other")

    # 4. Лексическая разметка неструктурированных текстов + агрегация на уровень страны
    pos_words = {"growth", "improvement", "increase", "gain", "longevity", "progress", "opportunity", "dividend", "resilience", "wellbeing"}
    neg_words = {"decline", "crisis", "drop", "fall", "aging", "depopulation", "mortality", "shortage", "burden", "vulnerability", "risk", "deficit"}
    aging_terms = {"aging", "ageing", "elderly", "pension", "longevity", "depopulation", "shrinking"}
    fertility_terms = {"fertility", "birth", "reproductive", "childbearing", "family"}
    migration_terms = {"migration", "migrant", "immigration", "emigration", "urbanization", "refugee"}

    def _score_text(txt: str) -> tuple[float, int, int, int]:
        tokens = re.findall(r"[a-z]+", str(txt or "").lower())
        if not tokens:
            return 0.0, 0, 0, 0
        pos = sum(1 for w in tokens if w in pos_words)
        neg = sum(1 for w in tokens if w in neg_words)
        sent = (pos - neg) / (pos + neg) if (pos + neg) > 0 else 0.0
        ag = sum(1 for w in tokens if w in aging_terms)
        ft = sum(1 for w in tokens if w in fertility_terms)
        mg = sum(1 for w in tokens if w in migration_terms)
        return round(sent, 4), ag, ft, mg

    scored = text_df["text"].map(_score_text)
    text_enriched = text_df.copy()
    text_enriched["sentiment_score"] = [s[0] for s in scored]
    text_enriched["aging_mentions"] = [s[1] for s in scored]
    text_enriched["fertility_mentions"] = [s[2] for s in scored]
    text_enriched["migration_mentions"] = [s[3] for s in scored]

    # Маппинг упоминаний стран в тексте для записей без country_code
    name_to_iso3 = {
        str(name).lower(): code
        for name, code in zip(countries_df["country_name"], countries_df["country_code"])
        if len(str(name)) >= 4
    }
    aliases = {
        "united states": "USA", "u.s.": "USA", "america": "USA",
        "russia": "RUS", "russian": "RUS", "uk": "GBR", "britain": "GBR",
        "south korea": "KOR", "korea": "KOR", "iran": "IRN", "egypt": "EGY",
        "vietnam": "VNM", "turkey": "TUR", "turkiye": "TUR", "china": "CHN",
        "india": "IND", "japan": "JPN", "germany": "DEU", "france": "FRA",
        "italy": "ITA", "spain": "ESP", "brazil": "BRA", "nigeria": "NGA",
    }
    name_to_iso3.update(aliases)

    def _infer_iso3(row: pd.Series) -> str | None:
        if pd.notna(row["country_code"]) and row["country_code"]:
            return row["country_code"]
        low = str(row["text"]).lower()
        for nm, code in aliases.items():
            if re.search(rf"\b{re.escape(nm)}\b", low):
                return code
        return None

    text_enriched["country_code"] = text_enriched.apply(_infer_iso3, axis=1)

    # Агрегаты текстов по странам
    country_text = (
        text_enriched.dropna(subset=["country_code"])
        .groupby("country_code", as_index=False)
        .agg(
            text_doc_count=("doc_id", "count"),
            text_avg_sentiment=("sentiment_score", "mean"),
            text_total_citations=("cited_by_count", "sum"),
            text_aging_mentions=("aging_mentions", "sum"),
            text_fertility_mentions=("fertility_mentions", "sum"),
            text_migration_mentions=("migration_mentions", "sum"),
            text_avg_words=("word_count", "mean"),
        )
    )
    panel = panel.merge(country_text, on="country_code", how="left")
    panel["text_doc_count"] = panel["text_doc_count"].fillna(0).astype(int)

    # 5. Производные демографические и меж-источниковые характеристики
    panel = panel.sort_values(["country_code", "year"]).reset_index(drop=True)
    panel["natural_increase"] = panel["birth_rate"] - panel["death_rate"]
    panel["dependency_ratio"] = (panel["pop_0_14"] + panel["pop_65plus"]) / panel["pop_15_64"] * 100.0
    panel["aging_index"] = panel["pop_65plus"] / panel["pop_0_14"].replace(0, np.nan) * 100.0
    panel["pop_declining"] = (panel["pop_growth_pct"] < 0).astype(int)
    panel["below_replacement"] = (panel["fertility_total"] < 2.1).astype(int)
    panel["log_gdp_pc"] = np.log10(panel["gdp_per_capita_ppp"].clip(lower=1))
    if "who_hale" in panel.columns:
        panel["unhealthy_life_years"] = panel["life_expectancy"] - panel["who_hale"]

    # Контроль качества до очистки
    before_missing = panel.isna().mean().round(4).to_dict()

    # Аккуратное заполнение редких пропусков внутри временного ряда страны (интерполяция + ffill/bfill, лимит <= 3 года)
    interp_cols = [
        "gdp_per_capita_ppp", "who_hale", "who_infant_mortality",
        "who_doctors_10k", "who_ncd_mortality", "health_exp_pc",
        "unemployment", "secondary_enroll",
    ]
    panel_clean = panel.copy()
    for col in interp_cols:
        if col in panel_clean.columns:
            panel_clean[col] = panel_clean.groupby("country_code")[col].transform(
                lambda s: s.interpolate(method="linear", limit=3, limit_direction="both")
            )
    # Пересчитываем производные после интерполяции
    panel_clean["log_gdp_pc"] = np.log10(panel_clean["gdp_per_capita_ppp"].clip(lower=1))
    if "who_hale" in panel_clean.columns:
        panel_clean["unhealthy_life_years"] = panel_clean["life_expectancy"] - panel_clean["who_hale"]

    after_missing = panel_clean.isna().mean().round(4).to_dict()
    dt = time.perf_counter() - t0

    stats = {
        "transform_seconds": round(dt, 4),
        "rows_total": int(len(panel_clean)),
        "countries_total": int(panel_clean["country_code"].nunique()),
        "years_range": [int(panel_clean["year"].min()), int(panel_clean["year"].max())],
        "missing_before_clean": {k: before_missing[k] for k in interp_cols if k in before_missing},
        "missing_after_clean": {k: after_missing[k] for k in interp_cols if k in after_missing},
    }
    return panel_clean, text_enriched, stats


# =============================================================================
# ЗАГРУЗКА В ХРАНИЛИЩА И БЕНЧМАРК ФОРМАТОВ (LOAD)
# =============================================================================
def load_to_storage(
    countries_df: pd.DataFrame,
    indicators_df: pd.DataFrame,
    obs_df: pd.DataFrame,
    who_long: pd.DataFrame,
    text_enriched: pd.DataFrame,
    panel_clean: pd.DataFrame,
    mode: str = "full",
) -> dict[str, Any]:
    """Сохраняет объединённые данные в SQLite (схема звезда), Parquet и CSV; замеряет время I/O."""
    db_path = DATA_DIR / "warehouse.sqlite"
    parquet_path = DATA_DIR / "warehouse.parquet"
    csv_path = PROC_DIR / "analytics_panel.csv"
    json_path = PROC_DIR / "analytics_panel.json"

    # 1. SQLite (с индексами и поддержкой инкрементального обновления)
    t0 = time.perf_counter()
    conn = sqlite3.connect(db_path)
    if mode == "full" or not db_path.exists():
        countries_df.to_sql("dim_countries", conn, if_exists="replace", index=False)
        indicators_df.to_sql("dim_indicators", conn, if_exists="replace", index=False)
        obs_df.to_sql("fact_wdi_observations", conn, if_exists="replace", index=False)
        who_long.to_sql("fact_who_health", conn, if_exists="replace", index=False)
        text_enriched.to_sql("fact_text_corpus", conn, if_exists="replace", index=False)
        panel_clean.to_sql("mart_country_year", conn, if_exists="replace", index=False)
        full_panel = panel_clean
    else:
        # Инкрементальное обновление (DELETE + INSERT по затронутым годам в рамках одной транзакции SQLite)
        # без потери исторических данных предшествующих лет; справочники и тексты сохраняются
        years_upd = tuple(sorted(int(y) for y in panel_clean["year"].unique().tolist()))
        placeholders = ",".join("?" for _ in years_upd)
        conn.execute(f"DELETE FROM fact_wdi_observations WHERE year IN ({placeholders})", years_upd)
        obs_df.to_sql("fact_wdi_observations", conn, if_exists="append", index=False)
        conn.execute(f"DELETE FROM fact_who_health WHERE year IN ({placeholders})", years_upd)
        who_long.to_sql("fact_who_health", conn, if_exists="append", index=False)
        conn.execute(f"DELETE FROM mart_country_year WHERE year IN ({placeholders})", years_upd)
        panel_clean.to_sql("mart_country_year", conn, if_exists="append", index=False)
        full_panel = pd.read_sql("SELECT * FROM mart_country_year ORDER BY country_code, year", conn)

    conn.execute("CREATE INDEX IF NOT EXISTS idx_mart_cy ON mart_country_year (country_code, year)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_obs_ciy ON fact_wdi_observations (country_code, indicator_code, year)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_who_cy ON fact_who_health (country_code, year)")
    conn.commit()
    sqlite_write_s = time.perf_counter() - t0

    # Прогрев и усреднённый замер чтения (5 прогонов) для устранения артефактов холодного старта
    _ = pd.read_sql("SELECT * FROM mart_country_year", conn)
    t_reads = []
    for _ in range(5):
        t0 = time.perf_counter()
        _ = pd.read_sql("SELECT * FROM mart_country_year", conn)
        t_reads.append(time.perf_counter() - t0)
    sqlite_read_s = float(np.mean(t_reads))
    conn.close()

    # 2. Parquet (колоночное хранилище со сжатием snappy)
    t0 = time.perf_counter()
    full_panel.to_parquet(parquet_path, index=False, compression="snappy")
    parquet_write_s = time.perf_counter() - t0

    _ = pd.read_parquet(parquet_path)  # прогрев pyarrow
    t_reads = []
    for _ in range(5):
        t0 = time.perf_counter()
        _ = pd.read_parquet(parquet_path)
        t_reads.append(time.perf_counter() - t0)
    parquet_read_s = float(np.mean(t_reads))

    # 3. CSV
    t0 = time.perf_counter()
    full_panel.to_csv(csv_path, index=False)
    csv_write_s = time.perf_counter() - t0

    _ = pd.read_csv(csv_path)
    t_reads = []
    for _ in range(5):
        t0 = time.perf_counter()
        _ = pd.read_csv(csv_path)
        t_reads.append(time.perf_counter() - t0)
    csv_read_s = float(np.mean(t_reads))

    # 4. JSON
    t0 = time.perf_counter()
    full_panel.to_json(json_path, orient="records")
    json_write_s = time.perf_counter() - t0

    _ = pd.read_json(json_path)
    t_reads = []
    for _ in range(5):
        t0 = time.perf_counter()
        _ = pd.read_json(json_path)
        t_reads.append(time.perf_counter() - t0)
    json_read_s = float(np.mean(t_reads))

    # Сохраняем тексты в Parquet и CSV
    text_enriched.to_parquet(PROC_DIR / "text_corpus.parquet", index=False)
    text_enriched.to_csv(PROC_DIR / "text_corpus.csv", index=False)
    countries_df.to_csv(PROC_DIR / "dim_countries.csv", index=False)

    return {
        "storage_benchmark": {
            "Parquet": {"write_s": round(parquet_write_s, 4), "read_s": round(parquet_read_s, 4), "size_kb": round(parquet_path.stat().st_size / 1024, 1)},
            "CSV":     {"write_s": round(csv_write_s, 4),     "read_s": round(csv_read_s, 4),     "size_kb": round(csv_path.stat().st_size / 1024, 1)},
            "JSON":    {"write_s": round(json_write_s, 4),    "read_s": round(json_read_s, 4),    "size_kb": round(json_path.stat().st_size / 1024, 1)},
            "SQLite":  {"write_s": round(sqlite_write_s, 4),  "read_s": round(sqlite_read_s, 4),  "size_kb": round(db_path.stat().st_size / 1024, 1)},
        }
    }


def run_pipeline(mode: str = "full", update_from_year: int = 2023) -> dict[str, Any]:
    t_total = time.perf_counter()
    sy = START_YEAR if mode == "full" else update_from_year
    print(f"=== ETL START (mode={mode}, years={sy}..{END_YEAR}) ===", flush=True)

    print("[1/5] Extracting XML (World Bank Countries Geo-Metadata + UN News RSS)...", flush=True)
    countries_df, t_xml = extract_wb_countries_xml()
    un_rss_df, t_rss = extract_un_rss_xml()
    iso2_to_iso3 = dict(zip(countries_df["iso2_code"], countries_df["country_code"]))
    print(f"      Countries XML: {countries_df.shape} ({t_xml:.2f}s) | UN RSS XML: {un_rss_df.shape} ({t_rss:.2f}s)", flush=True)

    print("[2/5] Extracting Relational WDI (14 indicators)...", flush=True)
    obs_df, indicators_df, t_wdi = extract_wb_observations(start_year=sy, end_year=END_YEAR)
    print(f"      WDI Observations: {obs_df.shape} ({t_wdi:.2f}s)", flush=True)

    print("[3/5] Extracting Independent JSON API (WHO GHO — 4 health indicators)...", flush=True)
    who_long, who_wide, t_who = extract_who_gho_json(start_year=sy, end_year=END_YEAR)
    print(f"      WHO GHO long: {who_long.shape}, wide: {who_wide.shape} ({t_who:.2f}s)", flush=True)

    print("[4/5] Extracting Unstructured Texts (OpenAlex Abstracts + GDELT News)...", flush=True)
    text_df, t_txt = extract_unstructured_texts(iso2_to_iso3)
    if not un_rss_df.empty:
        # Сохраняем UN RSS отдельно для демонстрации парсинга XML-новостей
        un_rss_df.to_csv(PROC_DIR / "un_rss_news.csv", index=False)
    print(f"      Text corpus: {text_df.shape} ({t_txt:.2f}s)", flush=True)

    print("[5/5] Transforming, Integrating & Loading to SQLite / Parquet / CSV / JSON...", flush=True)
    panel_clean, text_enriched, t_stats = build_integrated_warehouse(
        countries_df, indicators_df, obs_df, who_wide, text_df
    )
    load_stats = load_to_storage(
        countries_df, indicators_df, obs_df, who_long, text_enriched, panel_clean, mode=mode
    )

    total_s = round(time.perf_counter() - t_total, 2)
    report = {
        "mode": mode,
        "total_etl_seconds": total_s,
        "extract_seconds": {
            "WB_XML_Countries": round(t_xml, 3),
            "UN_RSS_XML": round(t_rss, 3),
            "WB_WDI_Relational": round(t_wdi, 3),
            "WHO_GHO_JSON": round(t_who, 3),
            "OpenAlex_GDELT_Text": round(t_txt, 3),
        },
        "source_counts": {
            "countries_xml": int(len(countries_df)),
            "un_rss_items": int(len(un_rss_df)),
            "wdi_observations": int(len(obs_df)),
            "who_gho_records": int(len(who_long)),
            "text_documents": int(len(text_enriched)),
            "text_matched_countries": int(text_enriched["country_code"].nunique()),
        },
        **t_stats,
        **load_stats,
    }
    out_file = OUT_DIR / ("etl_timings.json" if mode == "full" else "etl_update_timings.json")
    out_file.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"=== ETL DONE in {total_s}s | Panel: {panel_clean.shape} | Countries: {panel_clean['country_code'].nunique()} ===")
    print(json.dumps(report["storage_benchmark"], indent=2))
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="TOBD Course Project ETL Pipeline")
    parser.add_argument("--mode", choices=["full", "update"], default="full")
    parser.add_argument("--from-year", type=int, default=2023)
    args = parser.parse_args()
    run_pipeline(mode=args.mode, update_from_year=args.from_year)
