from scout.pipeline.cluster import _dedupe_cluster_membership


def test_no_keyword_appears_in_more_than_one_cluster():
    raw = [
        {"topic_label": "A", "primary_keyword": "foo", "keywords": ["foo", "foo bar"]},
        {"topic_label": "B", "primary_keyword": "foo bar", "keywords": ["foo bar", "baz"]},  # "foo bar" duplicated
    ]
    clusters = _dedupe_cluster_membership(raw)

    all_keywords = [kw for c in clusters for kw in c.keywords]
    assert len(all_keywords) == len(set(k.lower() for k in all_keywords))
    assert "baz" in [kw for c in clusters for kw in c.keywords]


def test_cluster_with_no_keywords_left_is_dropped():
    raw = [
        {"topic_label": "A", "primary_keyword": "foo", "keywords": ["foo"]},
        {"topic_label": "A again", "primary_keyword": "foo", "keywords": ["foo"]},  # fully duplicate
    ]
    clusters = _dedupe_cluster_membership(raw)
    assert len(clusters) == 1


def test_primary_keyword_falls_back_into_surviving_keywords():
    raw = [
        {"topic_label": "A", "primary_keyword": "foo", "keywords": ["foo", "bar"]},
        {"topic_label": "B", "primary_keyword": "foo", "keywords": ["foo", "baz"]},  # primary "foo" taken by first cluster
    ]
    clusters = _dedupe_cluster_membership(raw)
    second = [c for c in clusters if "baz" in c.keywords][0]
    assert second.primary_keyword.lower() in [k.lower() for k in second.keywords]
