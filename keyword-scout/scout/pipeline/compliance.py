from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel

from scout.config import ComplianceConfig
from scout.providers.base import KeywordIdea


class ComplianceVerdict(BaseModel):
    status: Literal["blocked", "review", "pass"]
    matched_rule: str | None = None


def classify_keyword(keyword: str, compliance: ComplianceConfig) -> ComplianceVerdict:
    """Case-insensitive substring match, inside words (spec section 7) —
    deliberately not word-boundary regex, so "cardiopulmonary" trips
    "cardiopulmonary" and a compound like "paracardiac" would trip "cardiac"."""
    lower = keyword.lower()
    for term in compliance.blocked:
        if term.lower() in lower:
            return ComplianceVerdict(status="blocked", matched_rule=term)
    for term in compliance.review:
        if term.lower() in lower:
            return ComplianceVerdict(status="review", matched_rule=term)
    return ComplianceVerdict(status="pass")


class FlaggedRow(BaseModel):
    keyword: str
    market: str
    source: str
    status: Literal["blocked", "review"]
    matched_rule: str


def _normalize_for_dedup(keyword: str) -> str:
    cleaned = re.sub(r"[^a-z0-9\s]", " ", keyword.lower())
    tokens = sorted(cleaned.split())
    return " ".join(tokens)


def dedup_keywords(keywords: list[KeywordIdea]) -> list[KeywordIdea]:
    """Collapse exact duplicates and near-duplicates (same words, any order/
    punctuation) within a market, keeping the highest-volume variant."""
    best: dict[tuple[str, str], KeywordIdea] = {}
    for kw in keywords:
        key = (kw.market, _normalize_for_dedup(kw.keyword))
        existing = best.get(key)
        if existing is None or (kw.volume or 0) > (existing.volume or 0):
            best[key] = kw
    return list(best.values())


def apply_min_volume(keywords: list[KeywordIdea], min_volume: int) -> list[KeywordIdea]:
    if min_volume <= 0:
        return keywords
    return [k for k in keywords if (k.volume or 0) >= min_volume]


class FilterResult(BaseModel):
    kept: list[KeywordIdea]
    flagged: list[FlaggedRow]
    dropped_low_volume: int


def run_filter_stage(
    keywords: list[KeywordIdea], compliance: ComplianceConfig, min_volume: int
) -> FilterResult:
    """Pipeline step 3: compliance, then dedup, then minimum-volume cutoff.

    Blocked keywords are excluded from everything downstream (clustering,
    scoring, briefs) but always recorded in `flagged`. Review-list keywords
    are also recorded in `flagged`, but stay in `kept` — they continue
    through the pipeline for a human to check at the brief stage.
    """
    kept: list[KeywordIdea] = []
    flagged: list[FlaggedRow] = []
    for kw in keywords:
        verdict = classify_keyword(kw.keyword, compliance)
        if verdict.status == "blocked":
            flagged.append(
                FlaggedRow(
                    keyword=kw.keyword,
                    market=kw.market,
                    source=kw.source,
                    status="blocked",
                    matched_rule=verdict.matched_rule or "",
                )
            )
            continue
        if verdict.status == "review":
            flagged.append(
                FlaggedRow(
                    keyword=kw.keyword,
                    market=kw.market,
                    source=kw.source,
                    status="review",
                    matched_rule=verdict.matched_rule or "",
                )
            )
        kept.append(kw)

    deduped = dedup_keywords(kept)
    before_volume_cut = len(deduped)
    thresholded = apply_min_volume(deduped, min_volume)
    dropped_low_volume = before_volume_cut - len(thresholded)

    return FilterResult(kept=thresholded, flagged=flagged, dropped_low_volume=dropped_low_volume)


_HEALTH_CLAIM_PROMPT = """You are checking a blog brief angle for a general-wellness device \
company (AeroCardia / ARO2) against its advertising compliance rules. ARO2 may NOT be \
described as diagnosing, detecting, screening, treating, preventing or curing anything, and \
may not make heart-rhythm, mortality, longevity or disease-risk claims.

Angle: "{angle}"

Does this angle rely on, or clearly imply, a health/medical claim (diagnosis, treatment, \
disease risk, heart-rhythm, mortality/longevity outcome) rather than a general-wellness or \
performance-training framing? Answer with exactly one word: YES or NO."""


def llm_flag_health_claim(angle: str, client, model: str) -> bool:
    """True if the LLM judges the angle relies on a health claim. Used as the
    second half of the brief-stage gate (word lists + LLM check, spec section 7)."""
    message = client.messages.create(
        model=model,
        max_tokens=8,
        messages=[{"role": "user", "content": _HEALTH_CLAIM_PROMPT.format(angle=angle)}],
    )
    text = "".join(block.text for block in message.content if hasattr(block, "text")).strip().upper()
    return text.startswith("YES")
