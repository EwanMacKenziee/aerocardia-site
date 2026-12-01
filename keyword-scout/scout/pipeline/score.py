from __future__ import annotations

import math

from pydantic import BaseModel

from scout.config import ProductFacts, ScoringWeights
from scout.pipeline.cluster import Cluster
from scout.providers.base import KeywordIdea

# Intent weights straight from the build spec, section 6. Transactional is
# capped below commercial-investigation "until ARO2 is on sale" — revisit
# once the product actually ships (see config.yaml product_facts.status).
_INTENT_INFORMATIONAL = 0.6
_INTENT_COMMERCIAL = 1.0
_INTENT_TRANSACTIONAL = 0.8
_INTENT_NAVIGATIONAL_COMPETITOR = 0.3

_COMPETITOR_MARKERS = ["garmin", "whoop", "apple watch", "vo2 master", "pnoe"]
_TRANSACTIONAL_MARKERS = ["buy", "price", "cost", "for sale", "shop", "discount", "coupon"]
_COMMERCIAL_MARKERS = ["best", "top", "review", "vs ", " vs", "compare", "comparison", "alternative"]


def classify_intent(keyword: str) -> float:
    """Heuristic search-intent classifier. The spec fixes the four weights
    but not how to assign a keyword to a bucket, so this uses simple lexical
    markers — cheap, deterministic, and good enough to rank clusters; revisit
    with an LLM pass if it misclassifies often in practice."""
    k = keyword.lower()
    if any(marker in k for marker in _COMPETITOR_MARKERS):
        return _INTENT_NAVIGATIONAL_COMPETITOR
    if any(marker in k for marker in _TRANSACTIONAL_MARKERS):
        return _INTENT_TRANSACTIONAL
    if any(marker in k for marker in _COMMERCIAL_MARKERS):
        return _INTENT_COMMERCIAL
    return _INTENT_INFORMATIONAL


def _relevance_tool() -> dict:
    return {
        "name": "submit_relevance_ratings",
        "description": "Rate how directly each topic answers the product's capabilities.",
        "input_schema": {
            "type": "object",
            "properties": {
                "ratings": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "primary_keyword": {"type": "string"},
                            "score": {"type": "integer", "minimum": 1, "maximum": 5},
                        },
                        "required": ["primary_keyword", "score"],
                    },
                }
            },
            "required": ["ratings"],
        },
    }


_RELEVANCE_PROMPT = """Product facts:
Name: {name}
Description: {description}
Does NOT do: {does_not}

For each topic below, rate 1-5 how directly the product's actual capabilities (as described \
above) answer that search topic. 5 = the product is a direct, central answer. 1 = unrelated or \
only answerable via a capability the product does not have (e.g. anything in "Does NOT do"). \
Rate the capability match only — do not rate marketing angle or compliance.

Topics:
{topics}"""


def rate_relevance(
    clusters: list[Cluster], product_facts: ProductFacts, client, model: str, batch_size: int = 20
) -> dict[str, int]:
    """Returns {primary_keyword.lower(): score 1-5}. Missing entries default
    to 3 (neutral) by the caller."""
    ratings: dict[str, int] = {}
    for i in range(0, len(clusters), batch_size):
        batch = clusters[i : i + batch_size]
        topics = "\n".join(f"- {c.primary_keyword} ({c.topic_label})" for c in batch)
        prompt = _RELEVANCE_PROMPT.format(
            name=product_facts.name,
            description=product_facts.description,
            does_not=", ".join(product_facts.does_not),
            topics=topics,
        )
        message = client.messages.create(
            model=model,
            max_tokens=2048,
            tools=[_relevance_tool()],
            tool_choice={"type": "tool", "name": "submit_relevance_ratings"},
            messages=[{"role": "user", "content": prompt}],
        )
        for block in message.content:
            if getattr(block, "type", None) == "tool_use" and block.name == "submit_relevance_ratings":
                for r in block.input.get("ratings", []):
                    ratings[r["primary_keyword"].lower().strip()] = int(r["score"])
    return ratings


class ClusterScore(BaseModel):
    cluster: Cluster
    total_volume: int
    avg_difficulty: float
    demand: float
    winnability: float
    relevance: float
    intent: float
    priority: float


def build_keyword_lookup(keywords: list[KeywordIdea]) -> dict[str, list[KeywordIdea]]:
    lookup: dict[str, list[KeywordIdea]] = {}
    for kw in keywords:
        lookup.setdefault(kw.keyword.lower().strip(), []).append(kw)
    return lookup


def score_clusters(
    clusters: list[Cluster],
    keyword_lookup: dict[str, list[KeywordIdea]],
    weights: ScoringWeights,
    relevance_scores: dict[str, int],
) -> list[ClusterScore]:
    staged = []
    for c in clusters:
        rows = [row for kw in c.keywords for row in keyword_lookup.get(kw.lower().strip(), [])]
        total_volume = sum(r.volume or 0 for r in rows)
        difficulties = [r.keyword_difficulty for r in rows if r.keyword_difficulty is not None]
        avg_difficulty = sum(difficulties) / len(difficulties) if difficulties else 50.0
        intent = sum(classify_intent(kw) for kw in c.keywords) / len(c.keywords)
        demand_raw = math.log1p(total_volume)
        staged.append((c, total_volume, avg_difficulty, demand_raw, intent))

    max_demand_raw = max((s[3] for s in staged), default=0.0) or 1.0

    scored: list[ClusterScore] = []
    for c, total_volume, avg_difficulty, demand_raw, intent in staged:
        demand = demand_raw / max_demand_raw
        winnability = 1 - (avg_difficulty / 100)
        relevance_1_5 = relevance_scores.get(c.primary_keyword.lower().strip(), 3)
        relevance = relevance_1_5 / 5
        priority = (
            (max(demand, 0.0) ** weights.demand)
            * (max(winnability, 0.0) ** weights.winnability)
            * (max(relevance, 0.0) ** weights.relevance)
            * (max(intent, 0.0) ** weights.intent)
        )
        scored.append(
            ClusterScore(
                cluster=c,
                total_volume=total_volume,
                avg_difficulty=round(avg_difficulty, 1),
                demand=round(demand, 4),
                winnability=round(winnability, 4),
                relevance=round(relevance, 4),
                intent=round(intent, 4),
                priority=round(priority, 4),
            )
        )
    scored.sort(key=lambda s: s.priority, reverse=True)
    return scored
