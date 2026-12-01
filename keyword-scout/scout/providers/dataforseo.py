from __future__ import annotations

import logging
from typing import Any

import httpx

from scout.cache import Cache
from scout.config import DataForSEOConfig, MarketConfig
from scout.providers.base import CostEstimate, KeywordIdea, Provider

logger = logging.getLogger(__name__)

# Endpoints confirmed against docs.dataforseo.com (Dec 2026):
#   dataforseo_labs/google/keyword_ideas/live
#   dataforseo_labs/google/ranked_keywords/live
# [VERIFY] keywords_data/google_ads/search_volume/live — path not confirmed
# against a live response; double-check before the first real run and adjust
# `_extract_metrics` below if the field names differ.

# Rough per-call prices for `estimate` (DataForSEO Live endpoints are billed
# per request/result, not a flat API-call fee). [VERIFY] against the account's
# actual pricing page before trusting the estimate to ±20% (acceptance
# criterion in the build spec).
_PRICE_KEYWORD_IDEAS_USD = 0.01
_PRICE_RANKED_KEYWORDS_USD = 0.01
_PRICE_SEARCH_VOLUME_USD = 0.0001  # priced per keyword, cheap bulk endpoint


def _extract_metrics(item: dict[str, Any]) -> dict[str, Any]:
    """Pull volume/cpc/competition/difficulty/trend out of a Labs or
    Keywords Data item, tolerating either response shape."""
    keyword_info = item.get("keyword_info") or {}
    keyword_properties = item.get("keyword_properties") or {}

    volume = keyword_info.get("search_volume", item.get("search_volume"))
    cpc = keyword_info.get("cpc", item.get("cpc"))
    competition = keyword_info.get("competition", item.get("competition"))
    difficulty = keyword_properties.get("keyword_difficulty", item.get("keyword_difficulty"))

    monthly = keyword_info.get("monthly_searches") or item.get("monthly_searches") or []
    trend = [m.get("search_volume") for m in monthly if m.get("search_volume") is not None] or None

    return {
        "volume": volume,
        "cpc": cpc,
        "competition": competition,
        "keyword_difficulty": difficulty,
        "trend_12mo": trend,
    }


class DataForSEOProvider(Provider):
    name = "dataforseo"

    def __init__(
        self,
        config: DataForSEOConfig,
        markets: dict[str, MarketConfig],
        login: str,
        password: str,
        cache: Cache,
        client: httpx.Client | None = None,
    ):
        self.config = config
        self.markets = markets
        self.cache = cache
        self._client = client or httpx.Client(
            base_url=config.base_url,
            auth=(login, password),
            timeout=30.0,
        )
        self.cache_hits = 0
        self.api_calls = 0

    def _post(self, path: str, payload: list[dict[str, Any]]) -> dict[str, Any]:
        cached = self.cache.get(path, {"payload": payload})
        if cached is not None:
            self.cache_hits += 1
            return cached
        resp = self._client.post(path, json=payload)
        resp.raise_for_status()
        data = resp.json()
        self.api_calls += 1
        if data.get("status_code") != 20000:
            raise RuntimeError(f"DataForSEO error on {path}: {data.get('status_message')}")
        self.cache.set(path, {"payload": payload}, data)
        return data

    def _items_for_market(self, path: str, market: str, task_body: dict[str, Any]) -> list[dict[str, Any]]:
        mkt = self.markets[market]
        payload = [{**task_body, "location_code": mkt.location_code, "language_code": mkt.language_code}]
        data = self._post(path, payload)
        tasks = data.get("tasks") or []
        if not tasks or not tasks[0].get("result"):
            return []
        return tasks[0]["result"][0].get("items") or []

    def get_keyword_ideas(self, seeds: list[str], markets: list[str]) -> list[KeywordIdea]:
        out: list[KeywordIdea] = []
        for market in markets:
            items = self._items_for_market(
                self.config.keyword_ideas_path,
                market,
                {"keywords": seeds, "limit": self.config.keyword_ideas_limit},
            )
            for item in items:
                metrics = _extract_metrics(item)
                keyword = item.get("keyword")
                if not keyword:
                    continue
                out.append(KeywordIdea(keyword=keyword, market=market, source="seed", **metrics))
        return out

    def get_ranked_keywords(self, domain: str, markets: list[str]) -> list[KeywordIdea]:
        out: list[KeywordIdea] = []
        for market in markets:
            items = self._items_for_market(
                self.config.ranked_keywords_path,
                market,
                {"target": domain, "limit": self.config.ranked_keywords_limit},
            )
            for item in items:
                keyword_data = item.get("keyword_data") or item
                metrics = _extract_metrics(keyword_data)
                keyword = keyword_data.get("keyword")
                if not keyword:
                    continue
                out.append(
                    KeywordIdea(keyword=keyword, market=market, source=f"competitor:{domain}", **metrics)
                )
        return out

    def get_search_volume(self, keywords: list[str], markets: list[str]) -> list[KeywordIdea]:
        out: list[KeywordIdea] = []
        for market in markets:
            items = self._items_for_market(
                self.config.search_volume_path,
                market,
                {"keywords": keywords},
            )
            for item in items:
                metrics = _extract_metrics(item)
                keyword = item.get("keyword")
                if not keyword:
                    continue
                out.append(KeywordIdea(keyword=keyword, market=market, source="gsc", **metrics))
        return out

    def estimate(self, seeds: list[str], competitors: list[str], markets: list[str]) -> CostEstimate:
        n_markets = len(markets)
        calls = n_markets * (1 + len(competitors))  # keyword_ideas + ranked_keywords per competitor
        cost = n_markets * _PRICE_KEYWORD_IDEAS_USD + n_markets * len(competitors) * _PRICE_RANKED_KEYWORDS_USD
        return CostEstimate(
            calls=calls,
            estimated_usd=round(cost, 4),
            notes=[
                "Pricing is a rough per-request estimate; [VERIFY] against the account's actual rate card.",
                "search_volume enrichment cost (for GSC-only keywords) is not included here; it depends on query volume.",
            ],
        )

    def close(self) -> None:
        self._client.close()
