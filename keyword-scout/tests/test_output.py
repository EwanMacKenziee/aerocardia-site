import csv

from scout.pipeline.cluster import Cluster
from scout.pipeline.compliance import FlaggedRow
from scout.pipeline.output import (
    write_ads_themes,
    write_clusters_csv,
    write_flagged_csv,
    write_gsc_queries_csv,
    write_keywords_csv,
    write_run_log,
)
from scout.pipeline.score import ClusterScore
from scout.providers.base import KeywordIdea


def test_write_keywords_csv_includes_cluster_label(tmp_path):
    keywords = [KeywordIdea(keyword="vo2 max test", market="US", source="seed", volume=100, cpc=1.1)]
    path = tmp_path / "keywords.csv"
    write_keywords_csv(path, keywords, cluster_by_keyword={"vo2 max test": "VO2 testing"})

    rows = list(csv.DictReader(path.open(encoding="utf-8")))
    assert rows[0]["keyword"] == "vo2 max test"
    assert rows[0]["cluster"] == "VO2 testing"
    assert rows[0]["volume"] == "100"


def test_write_clusters_csv_orders_columns(tmp_path):
    score = ClusterScore(
        cluster=Cluster(topic_label="VO2 testing", primary_keyword="vo2 max test", keywords=["vo2 max test"]),
        total_volume=1000,
        avg_difficulty=42.0,
        demand=0.8,
        winnability=0.58,
        relevance=0.6,
        intent=0.6,
        priority=0.17,
    )
    path = tmp_path / "clusters.csv"
    write_clusters_csv(path, [score])
    rows = list(csv.DictReader(path.open(encoding="utf-8")))
    assert rows[0]["primary_keyword"] == "vo2 max test"
    assert rows[0]["total_volume"] == "1000"


def test_write_flagged_csv_records_rule_hit(tmp_path):
    rows = [FlaggedRow(keyword="diagnose at home", market="CA", source="seed", status="blocked", matched_rule="diagnose")]
    path = tmp_path / "flagged.csv"
    write_flagged_csv(path, rows)
    written = list(csv.DictReader(path.open(encoding="utf-8")))
    assert written[0]["matched_rule"] == "diagnose"
    assert written[0]["status"] == "blocked"


def test_ads_themes_only_commercial_intent_sorted_by_volume(tmp_path):
    keywords = [
        KeywordIdea(keyword="what is vo2 max", market="US", source="seed", volume=9000),  # informational, excluded
        KeywordIdea(keyword="best vo2 max tracker", market="US", source="seed", volume=500),
        KeywordIdea(keyword="buy vo2 max tracker", market="US", source="seed", volume=800),
    ]
    path = tmp_path / "ads_themes.txt"
    write_ads_themes(path, keywords, count=50)
    lines = path.read_text(encoding="utf-8").splitlines()
    assert "what is vo2 max" not in lines
    assert lines == ["buy vo2 max tracker", "best vo2 max tracker"]


def test_ads_themes_respects_count_limit(tmp_path):
    keywords = [KeywordIdea(keyword=f"buy device {i}", market="US", source="seed", volume=i) for i in range(10)]
    path = tmp_path / "ads_themes.txt"
    write_ads_themes(path, keywords, count=3)
    lines = path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 3


def test_run_log_records_params_and_spend(tmp_path):
    path = tmp_path / "run.log"
    write_run_log(path, params={"seeds_file": "seeds.yaml"}, api_calls=4, cache_hits=2, estimated_spend_usd=0.5)
    text = path.read_text(encoding="utf-8")
    assert "seeds_file: seeds.yaml" in text
    assert "API calls made: 4" in text
    assert "Cache hits: 2" in text
    assert "0.5000" in text


def test_write_gsc_queries_csv_has_no_volume_or_cost_columns(tmp_path):
    queries = [
        KeywordIdea(
            keyword="vo2 max test canada",
            market="CA",
            source="gsc",
            clicks=12,
            impressions=340,
            position=4.2,
        )
    ]
    path = tmp_path / "gsc_queries.csv"
    write_gsc_queries_csv(path, queries)

    rows = list(csv.DictReader(path.open(encoding="utf-8")))
    assert set(rows[0].keys()) == {"query", "clicks", "impressions", "position"}
    assert rows[0]["query"] == "vo2 max test canada"
    assert rows[0]["clicks"] == "12"
    assert rows[0]["position"] == "4.2"
