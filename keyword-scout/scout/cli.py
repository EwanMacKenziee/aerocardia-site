from __future__ import annotations

import logging
from datetime import date
from pathlib import Path

import typer
from dotenv import load_dotenv

from scout.cache import Cache
from scout.config import ComplianceConfig, Config, SeedsConfig, Secrets
from scout.pipeline.cluster import cluster_keywords
from scout.pipeline.collect import collect_gsc_queries, collect_seed_and_competitor_keywords
from scout.pipeline.compliance import run_filter_stage
from scout.pipeline.enrich import enrich_gsc_queries
from scout.pipeline.output import (
    write_ads_themes,
    write_briefs,
    write_clusters_csv,
    write_flagged_csv,
    write_gsc_queries_csv,
    write_keywords_csv,
    write_run_log,
)
from scout.pipeline.score import build_keyword_lookup, rate_relevance, score_clusters
from scout.providers.base import KeywordIdea
from scout.providers.dataforseo import DataForSEOProvider
from scout.providers.gsc import try_build_gsc_provider

app = typer.Typer(help="Keyword Scout: keyword research -> compliance-filtered clusters -> blog briefs for aerocardia.com")
cache_app = typer.Typer(help="Manage the local API response cache.")
app.add_typer(cache_app, name="cache")

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("scout")


def _parse_competitors(competitors: str) -> list[str]:
    return [c.strip() for c in competitors.split(",") if c.strip()]


def _load_core():
    load_dotenv()
    config = Config.load("config.yaml")
    compliance_cfg = ComplianceConfig.load("compliance.yaml")
    secrets = Secrets.from_env()
    return config, compliance_cfg, secrets


@app.command()
def estimate(
    seeds: Path = typer.Option(..., "--seeds", help="Path to seeds.yaml"),
    competitors: str = typer.Option("", "--competitors", help="Comma-separated competitor domains"),
):
    """Show expected DataForSEO cost for `run` with these inputs, without calling the API."""
    config, _compliance_cfg, secrets = _load_core()
    seeds_cfg = SeedsConfig.load(seeds)
    cache = Cache("cache.sqlite3")
    provider = DataForSEOProvider(
        config.dataforseo, config.markets, secrets.dataforseo_login or "", secrets.dataforseo_password or "", cache
    )
    est = provider.estimate(seeds_cfg.seeds, _parse_competitors(competitors), seeds_cfg.markets)
    typer.echo(f"Estimated DataForSEO calls: {est.calls}")
    typer.echo(f"Estimated spend: ${est.estimated_usd:.4f} (budget cap: ${config.budget.max_spend_usd:.2f})")
    for note in est.notes:
        typer.echo(f"  note: {note}")
    cache.close()


@app.command("gsc-export")
def gsc_export(
    days: int = typer.Option(90, "--days", help="How many days of Search Console history to pull"),
):
    """Free path: dump aerocardia.com's own Search Console queries straight to CSV.

    No DataForSEO calls (no volume/CPC/difficulty) and no Anthropic calls (no
    clustering, scoring or briefs) - just the compliance word-list filter,
    which is plain Python and costs nothing. Requires GSC_CREDENTIALS_PATH
    and GSC_PROPERTY in .env; nothing else.
    """
    load_dotenv()
    secrets = Secrets.from_env()
    compliance_cfg = ComplianceConfig.load("compliance.yaml")

    if not secrets.has_gsc:
        typer.echo("GSC_CREDENTIALS_PATH / GSC_PROPERTY not set - required for gsc-export.", err=True)
        raise typer.Exit(1)

    gsc_provider = try_build_gsc_provider(secrets.gsc_credentials_path, secrets.gsc_property)
    if gsc_provider is None:
        typer.echo("GSC provider failed to initialize - check GSC_CREDENTIALS_PATH and GSC_PROPERTY.", err=True)
        raise typer.Exit(1)

    queries = collect_gsc_queries(gsc_provider, days=days)
    logger.info("Pulled %d queries from Search Console", len(queries))

    filter_result = run_filter_stage(queries, compliance_cfg, min_volume=0)

    out_dir = Path("out") / date.today().isoformat()
    write_gsc_queries_csv(out_dir / "gsc_queries.csv", filter_result.kept)
    write_flagged_csv(out_dir / "gsc_flagged.csv", filter_result.flagged)

    typer.echo(
        f"Done. {len(filter_result.kept)} queries written to {out_dir}/gsc_queries.csv "
        f"({len(filter_result.flagged)} flagged to {out_dir}/gsc_flagged.csv). No API spend."
    )


@cache_app.command("clear")
def cache_clear():
    """Delete every cached API response, so the next run pays for fresh data."""
    cache = Cache("cache.sqlite3")
    n = cache.clear()
    cache.close()
    typer.echo(f"Cleared {n} cached entries.")


@app.command()
def run(
    seeds: Path = typer.Option("seeds.yaml", "--seeds", help="Path to seeds.yaml"),
    competitors: str = typer.Option("", "--competitors", help="Comma-separated competitor domains"),
    top: int = typer.Option(15, "--top", help="Number of briefs to write"),
    gsc_only: bool = typer.Option(False, "--gsc-only", help="Skip seed/competitor collection; use only aerocardia.com's Search Console queries"),
    force: bool = typer.Option(False, "--force", help="Run even if the estimate exceeds the budget cap in config.yaml"),
):
    """Run the full pipeline: collect -> enrich -> filter -> cluster -> score -> output."""
    config, compliance_cfg, secrets = _load_core()
    seeds_cfg = SeedsConfig.load(seeds)
    config.output.top_n_briefs = top

    if not secrets.has_dataforseo:
        typer.echo("DATAFORSEO_LOGIN / DATAFORSEO_PASSWORD not set - required for volumes and enrichment.", err=True)
        raise typer.Exit(1)
    if not secrets.has_anthropic:
        typer.echo("ANTHROPIC_API_KEY not set - required for clustering, scoring and briefs.", err=True)
        raise typer.Exit(1)

    run_date = date.today().isoformat()
    out_dir = Path("out") / run_date

    cache = Cache("cache.sqlite3")
    provider = DataForSEOProvider(config.dataforseo, config.markets, secrets.dataforseo_login, secrets.dataforseo_password, cache)

    competitor_list = _parse_competitors(competitors)
    est = provider.estimate(seeds_cfg.seeds, competitor_list, seeds_cfg.markets)
    if est.estimated_usd > config.budget.max_spend_usd and not force:
        typer.echo(
            f"Estimated spend ${est.estimated_usd:.2f} exceeds the budget cap "
            f"${config.budget.max_spend_usd:.2f} in config.yaml. Re-run with --force to proceed anyway.",
            err=True,
        )
        raise typer.Exit(1)

    keywords: list[KeywordIdea] = []
    if not gsc_only:
        keywords += collect_seed_and_competitor_keywords(provider, seeds_cfg, competitor_list)
    else:
        logger.info("--gsc-only: skipping seed/competitor collection")

    gsc_provider = try_build_gsc_provider(secrets.gsc_credentials_path, secrets.gsc_property)
    gsc_keywords = collect_gsc_queries(gsc_provider)
    if gsc_keywords:
        keywords += enrich_gsc_queries(gsc_keywords, provider, seeds_cfg.markets)

    logger.info("Collected %d raw keyword rows", len(keywords))
    filter_result = run_filter_stage(keywords, compliance_cfg, seeds_cfg.min_volume)
    logger.info(
        "After compliance/dedup/volume filter: %d kept, %d flagged, %d dropped for low volume",
        len(filter_result.kept),
        len(filter_result.flagged),
        filter_result.dropped_low_volume,
    )

    import anthropic

    client = anthropic.Anthropic(api_key=secrets.anthropic_api_key)

    unique_keywords = sorted({kw.keyword for kw in filter_result.kept}, key=str.lower)
    clusters = cluster_keywords(unique_keywords, client, config.anthropic.model, config.anthropic.cluster_batch_size)
    logger.info("Clustered %d unique keywords into %d clusters", len(unique_keywords), len(clusters))

    relevance_scores = rate_relevance(clusters, config.product_facts, client, config.anthropic.model)
    lookup = build_keyword_lookup(filter_result.kept)
    scores = score_clusters(clusters, lookup, config.scoring_weights, relevance_scores)

    cluster_by_keyword: dict[str, str] = {}
    for s in scores:
        for kw in s.cluster.keywords:
            cluster_by_keyword[kw.lower().strip()] = s.cluster.topic_label

    write_keywords_csv(out_dir / "keywords.csv", filter_result.kept, cluster_by_keyword)
    write_clusters_csv(out_dir / "clusters.csv", scores)
    write_ads_themes(out_dir / "ads_themes.txt", filter_result.kept, config.output.ads_themes_count)

    briefs_written, brief_drops = write_briefs(out_dir, scores, config, compliance_cfg, client, config.anthropic.model)
    write_flagged_csv(out_dir / "flagged.csv", filter_result.flagged + brief_drops)

    write_run_log(
        out_dir / "run.log",
        params={
            "seeds_file": str(seeds),
            "competitors": competitor_list,
            "markets": seeds_cfg.markets,
            "min_volume": seeds_cfg.min_volume,
            "top": top,
            "gsc_only": gsc_only,
        },
        api_calls=provider.api_calls,
        cache_hits=provider.cache_hits,
        estimated_spend_usd=est.estimated_usd,
    )

    provider.close()
    cache.close()
    typer.echo(f"Done. {briefs_written} briefs written under {out_dir}/")


if __name__ == "__main__":
    app()
