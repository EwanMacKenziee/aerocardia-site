import json
from pathlib import Path

import httpx
import respx

from scout.cache import Cache
from scout.config import DataForSEOConfig, MarketConfig
from scout.providers.dataforseo import DataForSEOProvider

FIXTURES = Path(__file__).parent / "fixtures"


def _config() -> DataForSEOConfig:
    return DataForSEOConfig(
        base_url="https://api.dataforseo.com",
        keyword_ideas_path="/v3/dataforseo_labs/google/keyword_ideas/live",
        ranked_keywords_path="/v3/dataforseo_labs/google/ranked_keywords/live",
        search_volume_path="/v3/keywords_data/google_ads/search_volume/live",
    )


def _markets() -> dict[str, MarketConfig]:
    return {"US": MarketConfig(location_code=2840, language_code="en")}


@respx.mock
def test_get_keyword_ideas_parses_recorded_response(tmp_path):
    fixture = json.loads((FIXTURES / "dataforseo_keyword_ideas.json").read_text())
    respx.post("https://api.dataforseo.com/v3/dataforseo_labs/google/keyword_ideas/live").mock(
        return_value=httpx.Response(200, json=fixture)
    )

    cache = Cache(tmp_path / "cache.sqlite3")
    provider = DataForSEOProvider(_config(), _markets(), "login", "password", cache)

    ideas = provider.get_keyword_ideas(["vo2 max"], ["US"])

    assert {i.keyword for i in ideas} == {"vo2 max test", "vo2 max tracker"}
    by_keyword = {i.keyword: i for i in ideas}
    assert by_keyword["vo2 max test"].volume == 4400
    assert by_keyword["vo2 max test"].cpc == 1.2
    assert by_keyword["vo2 max test"].keyword_difficulty == 42
    assert by_keyword["vo2 max test"].trend_12mo == [4200, 4600]
    assert provider.api_calls == 1
    assert provider.cache_hits == 0

    cache.close()


@respx.mock
def test_second_call_with_same_params_hits_cache_not_api(tmp_path):
    fixture = json.loads((FIXTURES / "dataforseo_keyword_ideas.json").read_text())
    route = respx.post("https://api.dataforseo.com/v3/dataforseo_labs/google/keyword_ideas/live").mock(
        return_value=httpx.Response(200, json=fixture)
    )

    cache = Cache(tmp_path / "cache.sqlite3")
    provider = DataForSEOProvider(_config(), _markets(), "login", "password", cache)

    provider.get_keyword_ideas(["vo2 max"], ["US"])
    provider.get_keyword_ideas(["vo2 max"], ["US"])

    assert route.call_count == 1
    assert provider.api_calls == 1
    assert provider.cache_hits == 1

    cache.close()


@respx.mock
def test_get_ranked_keywords_parses_nested_keyword_data(tmp_path):
    fixture = json.loads((FIXTURES / "dataforseo_ranked_keywords.json").read_text())
    respx.post("https://api.dataforseo.com/v3/dataforseo_labs/google/ranked_keywords/live").mock(
        return_value=httpx.Response(200, json=fixture)
    )

    cache = Cache(tmp_path / "cache.sqlite3")
    provider = DataForSEOProvider(_config(), _markets(), "login", "password", cache)

    ranked = provider.get_ranked_keywords("vo2master.com", ["US"])

    assert len(ranked) == 1
    assert ranked[0].keyword == "metabolic testing near me"
    assert ranked[0].source == "competitor:vo2master.com"
    assert ranked[0].volume == 1300
    assert ranked[0].keyword_difficulty == 55

    cache.close()
