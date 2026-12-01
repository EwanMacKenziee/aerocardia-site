from scout.pipeline.compliance import classify_keyword, dedup_keywords, run_filter_stage
from scout.providers.base import KeywordIdea


def test_blocked_terms_are_blocked(compliance_cfg):
    for term in ["diagnose this issue", "early disease detection", "COPD symptoms", "spirometry at home", "ECG patch"]:
        verdict = classify_keyword(term, compliance_cfg)
        assert verdict.status == "blocked", term


def test_blocklist_matches_inside_words(compliance_cfg):
    # "cardiopulmonary" should trip even embedded in a longer phrase.
    verdict = classify_keyword("best cardiopulmonary exercise test device", compliance_cfg)
    assert verdict.status == "blocked"


def test_review_terms_are_review_not_blocked(compliance_cfg):
    for term in ["heart health tips", "oxygen saturation tracker", "blood pressure watch"]:
        verdict = classify_keyword(term, compliance_cfg)
        assert verdict.status == "review", term


def test_clean_keyword_passes(compliance_cfg):
    verdict = classify_keyword("vo2 max test at home", compliance_cfg)
    assert verdict.status == "pass"


def test_run_filter_stage_never_keeps_blocked_terms(compliance_cfg):
    keywords = [
        KeywordIdea(keyword="vo2 max test", market="CA", source="seed", volume=100),
        KeywordIdea(keyword="diagnose heart disease at home", market="CA", source="seed", volume=500),
        KeywordIdea(keyword="heart health for runners", market="CA", source="seed", volume=200),
    ]
    result = run_filter_stage(keywords, compliance_cfg, min_volume=0)

    kept_terms = {k.keyword for k in result.kept}
    assert "diagnose heart disease at home" not in kept_terms
    assert "vo2 max test" in kept_terms
    assert "heart health for runners" in kept_terms  # review terms stay in the pipeline

    flagged_terms = {(row.keyword, row.status) for row in result.flagged}
    assert ("diagnose heart disease at home", "blocked") in flagged_terms
    assert ("heart health for runners", "review") in flagged_terms


def test_blocked_terms_never_silently_dropped(compliance_cfg):
    """Every blocklisted fixture term must land in `flagged`, never just vanish."""
    fixture_terms = ["diagnose", "disease", "copd", "asthma", "arrhythmia", "patient", "clinical", "ecg"]
    keywords = [KeywordIdea(keyword=f"{t} tracking", market="CA", source="seed", volume=50) for t in fixture_terms]
    result = run_filter_stage(keywords, compliance_cfg, min_volume=0)

    assert len(result.flagged) == len(fixture_terms)
    assert len(result.kept) == 0


def test_dedup_collapses_near_duplicates_keeping_highest_volume():
    keywords = [
        KeywordIdea(keyword="vo2 max test", market="CA", source="seed", volume=100),
        KeywordIdea(keyword="VO2 Max Test!", market="CA", source="seed", volume=400),
        KeywordIdea(keyword="test vo2 max", market="CA", source="seed", volume=50),
        KeywordIdea(keyword="vo2 max test", market="US", source="seed", volume=900),  # different market, kept separately
    ]
    deduped = dedup_keywords(keywords)
    ca_rows = [k for k in deduped if k.market == "CA"]
    us_rows = [k for k in deduped if k.market == "US"]
    assert len(ca_rows) == 1
    assert ca_rows[0].volume == 400
    assert len(us_rows) == 1


def test_min_volume_cutoff(compliance_cfg):
    keywords = [
        KeywordIdea(keyword="rare vo2 term", market="CA", source="seed", volume=5),
        KeywordIdea(keyword="popular vo2 term", market="CA", source="seed", volume=500),
    ]
    result = run_filter_stage(keywords, compliance_cfg, min_volume=20)
    kept_terms = {k.keyword for k in result.kept}
    assert "popular vo2 term" in kept_terms
    assert "rare vo2 term" not in kept_terms
    assert result.dropped_low_volume == 1
