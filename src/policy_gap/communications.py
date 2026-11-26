"""A small auditable dictionary corpus; no retrospective NLP forecast claims."""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd
from lxml import html

DICTIONARIES = {
    "inflation": ("inflation", "prices", "price pressures"),
    "growth": ("growth", "demand", "gdp", "activity"),
    "labour": ("wage", "wages", "employment", "unemployment", "labour"),
    "tightening": ("restrictive", "tightening", "raise", "increase bank rate"),
    "easing": ("reduce", "reduction", "easing", "cut bank rate"),
    "financial_stability": ("financial stability", "liquidity", "financial conditions"),
    "uncertainty": ("uncertain", "uncertainty", "risks", "risk"),
}


def dictionary_counts(text: str) -> dict:
    text = " ".join(text.lower().split())
    words = re.findall(r"\b[a-z]+\b", text)
    if not words:
        raise ValueError("No communication text")
    return {
        key: sum(
            len(re.findall(r"\b" + re.escape(term) + r"\b", text)) for term in terms
        )
        for key, terms in DICTIONARIES.items()
    } | {"word_count": len(words)}


def communication_corpus(
    base: Path, meetings: pd.DataFrame, sources: dict
) -> dict[str, pd.DataFrame]:
    rows, examples = [], []
    for meeting in meetings.itertuples():
        date = pd.Timestamp(meeting.Datetime)
        name = "mpc_2026_" + date.strftime("%B").lower() + ".html"
        payload = base / name
        doc = html.fromstring(payload.read_bytes())
        # The article/main is selected to avoid menu/footer dictionary counts.
        main = doc.xpath("//main") or doc.xpath("//article")
        if not main:
            raise ValueError(f"Communication content container absent: {name}")
        for element in main[0].xpath(".//script|.//style|.//nav"):
            element.drop_tree()
        text = " ".join(main[0].text_content().split())
        count = dictionary_counts(text)
        published = date.isoformat()
        row = {
            "document": name,
            "published_at": published,
            "conservative_available_at": (date + pd.Timedelta(days=1)).isoformat(),
            "source_url": sources[name],
            **count,
            "corpus_grade": "FOUR_OFFICIAL_SUMMARY_PAGES_NOT_COMPLETE_HISTORICAL_CORPUS",
            "validation": "TRANSPARENT_DICTIONARY_NOT_MANUALLY_VALIDATED_SENTIMENT",
        }
        for key, terms in DICTIONARIES.items():
            row[key + "_per_1000_words"] = 1000 * count[key] / count["word_count"]
            sentence = next(
                (
                    s
                    for s in re.split(r"(?<=[.!?])\s+", text)
                    if re.search(
                        r"\b(?:" + "|".join(re.escape(t) for t in terms) + r")\b",
                        s.lower(),
                    )
                ),
                "",
            )
            examples.append(
                {
                    "document": name,
                    "category": key,
                    "source_excerpt": sentence[:900],
                    "purpose": "MANUAL_REVIEW_FIXTURE_NOT_ECONOMIC_LABEL",
                }
            )
        rows.append(row)
    return {
        "communication_indicators": pd.DataFrame(rows),
        "communication_review_examples": pd.DataFrame(examples),
    }
