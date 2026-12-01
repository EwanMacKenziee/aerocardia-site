from __future__ import annotations

from scout.providers.base import KeywordIdea, Provider


def enrich_gsc_queries(gsc_keywords: list[KeywordIdea], provider: Provider, markets: list[str]) -> list[KeywordIdea]:
    """GSC gives clicks/impressions/position but no volume/CPC/difficulty.
    Backfill those via a bulk search-volume lookup, one call per market,
    carrying the original GSC metrics along."""
    if not gsc_keywords:
        return []

    keyword_strs = [k.keyword for k in gsc_keywords]
    by_keyword = {k.keyword: k for k in gsc_keywords}

    out: list[KeywordIdea] = []
    for market in markets:
        volume_rows = provider.get_search_volume(keyword_strs, [market])
        for row in volume_rows:
            original = by_keyword.get(row.keyword)
            out.append(
                KeywordIdea(
                    keyword=row.keyword,
                    market=market,
                    source="gsc",
                    volume=row.volume,
                    cpc=row.cpc,
                    competition=row.competition,
                    keyword_difficulty=row.keyword_difficulty,
                    trend_12mo=row.trend_12mo,
                    clicks=original.clicks if original else None,
                    impressions=original.impressions if original else None,
                    position=original.position if original else None,
                )
            )
    return out
