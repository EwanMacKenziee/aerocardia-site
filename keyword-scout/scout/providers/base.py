from __future__ import annotations

from abc import ABC, abstractmethod

from pydantic import BaseModel


class KeywordIdea(BaseModel):
    """A single keyword with whatever metrics its source provided.

    Metrics are optional because sources differ: a GSC query has clicks and
    position but no volume until enrich.py backfills it; a DataForSEO idea
    has volume/cpc/competition/difficulty straight away.
    """

    keyword: str
    market: str  # "CA" or "US"
    source: str  # "seed", "competitor:<domain>", "gsc"
    volume: int | None = None
    cpc: float | None = None
    competition: float | None = None  # 0-1
    keyword_difficulty: float | None = None  # 0-100
    trend_12mo: list[int] | None = None
    clicks: int | None = None
    impressions: int | None = None
    position: float | None = None


class CostEstimate(BaseModel):
    calls: int
    estimated_usd: float
    notes: list[str] = []


class Provider(ABC):
    name: str

    @abstractmethod
    def get_keyword_ideas(self, seeds: list[str], markets: list[str]) -> list[KeywordIdea]:
        """Expand seed terms into related keyword ideas with metrics."""

    @abstractmethod
    def get_ranked_keywords(self, domain: str, markets: list[str]) -> list[KeywordIdea]:
        """Keywords a competitor domain already ranks for, with metrics."""

    @abstractmethod
    def get_search_volume(self, keywords: list[str], markets: list[str]) -> list[KeywordIdea]:
        """Bulk volume/CPC/competition lookup for exact keyword strings
        (used to enrich keywords collected without metrics, e.g. GSC queries)."""

    @abstractmethod
    def estimate(self, seeds: list[str], competitors: list[str], markets: list[str]) -> CostEstimate:
        """Estimate the cost of the calls `run` would make, without calling the API."""
