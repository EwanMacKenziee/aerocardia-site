from __future__ import annotations

import logging

from scout.config import SeedsConfig
from scout.providers.base import KeywordIdea, Provider
from scout.providers.gsc import GSCProvider

logger = logging.getLogger(__name__)


def collect_seed_and_competitor_keywords(
    provider: Provider, seeds_cfg: SeedsConfig, competitors: list[str]
) -> list[KeywordIdea]:
    keywords: list[KeywordIdea] = []
    keywords += provider.get_keyword_ideas(seeds_cfg.seeds, seeds_cfg.markets)
    for domain in competitors:
        keywords += provider.get_ranked_keywords(domain, seeds_cfg.markets)
        logger.info("Collected %d candidate keywords after %s", len(keywords), domain)
    return keywords


def collect_gsc_queries(gsc: GSCProvider | None, days: int = 90) -> list[KeywordIdea]:
    if gsc is None:
        return []
    return gsc.get_queries(days=days)
