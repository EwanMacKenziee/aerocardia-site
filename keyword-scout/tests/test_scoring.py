from scout.config import ScoringWeights
from scout.pipeline.cluster import Cluster
from scout.pipeline.score import build_keyword_lookup, classify_intent, score_clusters
from scout.providers.base import KeywordIdea


def test_classify_intent_buckets():
    assert classify_intent("garmin vs aro2") == 0.3  # navigational to competitor
    assert classify_intent("buy vo2 max tracker") == 0.8  # transactional
    assert classify_intent("best vo2 max tracker review") == 1.0  # commercial investigation
    assert classify_intent("what is vo2 max") == 0.6  # informational


def test_higher_volume_cluster_scores_higher_demand():
    weights = ScoringWeights()
    keywords = [
        KeywordIdea(keyword="small topic", market="CA", source="seed", volume=20, keyword_difficulty=50),
        KeywordIdea(keyword="big topic", market="CA", source="seed", volume=5000, keyword_difficulty=50),
    ]
    clusters = [
        Cluster(topic_label="small", primary_keyword="small topic", keywords=["small topic"]),
        Cluster(topic_label="big", primary_keyword="big topic", keywords=["big topic"]),
    ]
    lookup = build_keyword_lookup(keywords)
    scores = score_clusters(clusters, lookup, weights, relevance_scores={})

    by_keyword = {s.cluster.primary_keyword: s for s in scores}
    assert by_keyword["big topic"].demand > by_keyword["small topic"].demand
    assert by_keyword["big topic"].priority > by_keyword["small topic"].priority


def test_higher_difficulty_lowers_winnability():
    weights = ScoringWeights()
    keywords = [
        KeywordIdea(keyword="easy topic", market="CA", source="seed", volume=500, keyword_difficulty=10),
        KeywordIdea(keyword="hard topic", market="CA", source="seed", volume=500, keyword_difficulty=90),
    ]
    clusters = [
        Cluster(topic_label="easy", primary_keyword="easy topic", keywords=["easy topic"]),
        Cluster(topic_label="hard", primary_keyword="hard topic", keywords=["hard topic"]),
    ]
    lookup = build_keyword_lookup(keywords)
    scores = score_clusters(clusters, lookup, weights, relevance_scores={})

    by_keyword = {s.cluster.primary_keyword: s for s in scores}
    assert by_keyword["easy topic"].winnability > by_keyword["hard topic"].winnability
    assert by_keyword["easy topic"].priority > by_keyword["hard topic"].priority


def test_relevance_score_feeds_into_priority():
    weights = ScoringWeights()
    keywords = [
        KeywordIdea(keyword="on topic", market="CA", source="seed", volume=500, keyword_difficulty=50),
        KeywordIdea(keyword="off topic", market="CA", source="seed", volume=500, keyword_difficulty=50),
    ]
    clusters = [
        Cluster(topic_label="on", primary_keyword="on topic", keywords=["on topic"]),
        Cluster(topic_label="off", primary_keyword="off topic", keywords=["off topic"]),
    ]
    lookup = build_keyword_lookup(keywords)
    scores = score_clusters(clusters, lookup, weights, relevance_scores={"on topic": 5, "off topic": 1})

    by_keyword = {s.cluster.primary_keyword: s for s in scores}
    assert by_keyword["on topic"].priority > by_keyword["off topic"].priority


def test_total_volume_sums_across_markets():
    keywords = [
        KeywordIdea(keyword="vo2 max test", market="CA", source="seed", volume=100),
        KeywordIdea(keyword="vo2 max test", market="US", source="seed", volume=900),
    ]
    clusters = [Cluster(topic_label="t", primary_keyword="vo2 max test", keywords=["vo2 max test"])]
    lookup = build_keyword_lookup(keywords)
    scores = score_clusters(clusters, lookup, ScoringWeights(), relevance_scores={})
    assert scores[0].total_volume == 1000
