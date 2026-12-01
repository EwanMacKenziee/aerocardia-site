from __future__ import annotations

import os
from pathlib import Path

import yaml
from pydantic import BaseModel


class MarketConfig(BaseModel):
    location_code: int
    language_code: str = "en"


class BudgetConfig(BaseModel):
    max_spend_usd: float


class DataForSEOConfig(BaseModel):
    base_url: str
    keyword_ideas_path: str
    ranked_keywords_path: str
    search_volume_path: str
    keyword_ideas_limit: int = 200
    ranked_keywords_limit: int = 200


class AnthropicConfig(BaseModel):
    model: str
    cluster_batch_size: int = 40


class ProductFacts(BaseModel):
    name: str
    company: str
    description: str
    does_not: list[str] = []
    status: str = "pre-launch"


class InternalLink(BaseModel):
    title: str
    url: str


class ScoringWeights(BaseModel):
    demand: float = 1.0
    winnability: float = 1.0
    relevance: float = 1.0
    intent: float = 1.0


class OutputConfig(BaseModel):
    top_n_briefs: int = 15
    ads_themes_count: int = 50


class Config(BaseModel):
    markets: dict[str, MarketConfig]
    budget: BudgetConfig
    dataforseo: DataForSEOConfig
    anthropic: AnthropicConfig
    product_facts: ProductFacts
    internal_links: list[InternalLink]
    scoring_weights: ScoringWeights
    output: OutputConfig

    @classmethod
    def load(cls, path: str | Path = "config.yaml") -> "Config":
        with open(path, encoding="utf-8") as f:
            raw = yaml.safe_load(f)
        return cls.model_validate(raw)


class ComplianceConfig(BaseModel):
    blocked: list[str]
    review: list[str]

    @classmethod
    def load(cls, path: str | Path = "compliance.yaml") -> "ComplianceConfig":
        with open(path, encoding="utf-8") as f:
            raw = yaml.safe_load(f)
        return cls.model_validate(raw)


class SeedsConfig(BaseModel):
    seeds: list[str]
    markets: list[str]
    min_volume: int = 0

    @classmethod
    def load(cls, path: str | Path) -> "SeedsConfig":
        with open(path, encoding="utf-8") as f:
            raw = yaml.safe_load(f)
        return cls.model_validate(raw)


class Secrets(BaseModel):
    """Loaded from environment variables (populated from .env by the CLI)."""

    dataforseo_login: str | None = None
    dataforseo_password: str | None = None
    anthropic_api_key: str | None = None
    gsc_credentials_path: str | None = None
    gsc_property: str | None = None

    @classmethod
    def from_env(cls) -> "Secrets":
        return cls(
            dataforseo_login=os.environ.get("DATAFORSEO_LOGIN") or None,
            dataforseo_password=os.environ.get("DATAFORSEO_PASSWORD") or None,
            anthropic_api_key=os.environ.get("ANTHROPIC_API_KEY") or None,
            gsc_credentials_path=os.environ.get("GSC_CREDENTIALS_PATH") or None,
            gsc_property=os.environ.get("GSC_PROPERTY") or None,
        )

    @property
    def has_dataforseo(self) -> bool:
        return bool(self.dataforseo_login and self.dataforseo_password)

    @property
    def has_gsc(self) -> bool:
        return bool(self.gsc_credentials_path and self.gsc_property)

    @property
    def has_anthropic(self) -> bool:
        return bool(self.anthropic_api_key)
