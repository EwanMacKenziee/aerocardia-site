from __future__ import annotations

import logging
from datetime import date, timedelta

from scout.providers.base import KeywordIdea

logger = logging.getLogger(__name__)


class GSCProvider:
    """aerocardia.com's own Search Console queries.

    Not part of the `Provider` interface in base.py — GSC returns click/
    impression/position data, not volume/CPC/competition, so its keywords
    get enriched separately via DataForSEO's search_volume endpoint
    (pipeline/enrich.py) before they can be clustered and scored.
    """

    def __init__(self, credentials_path: str, property_url: str):
        self.property_url = property_url
        # Imported lazily so the googleapiclient dependency is only required
        # when GSC is actually configured.
        from google.oauth2 import service_account  # type: ignore
        from googleapiclient.discovery import build  # type: ignore

        creds = service_account.Credentials.from_service_account_file(
            credentials_path,
            scopes=["https://www.googleapis.com/auth/webmasters.readonly"],
        )
        self._service = build("searchconsole", "v1", credentials=creds, cache_discovery=False)

    def get_queries(self, days: int = 90, row_limit: int = 5000) -> list[KeywordIdea]:
        end = date.today() - timedelta(days=3)  # GSC data lags ~2-3 days
        start = end - timedelta(days=days)
        body = {
            "startDate": start.isoformat(),
            "endDate": end.isoformat(),
            "dimensions": ["query"],
            "rowLimit": row_limit,
        }
        response = self._service.searchanalytics().query(siteUrl=self.property_url, body=body).execute()
        rows = response.get("rows", [])
        out: list[KeywordIdea] = []
        for row in rows:
            query = row["keys"][0]
            out.append(
                KeywordIdea(
                    keyword=query,
                    market="CA",  # GSC queries aren't split by market here; refined during enrichment
                    source="gsc",
                    clicks=int(row.get("clicks", 0)),
                    impressions=int(row.get("impressions", 0)),
                    position=round(float(row.get("position", 0)), 1),
                )
            )
        return out


def try_build_gsc_provider(credentials_path: str | None, property_url: str | None) -> GSCProvider | None:
    """Returns None (with a logged warning) instead of raising when GSC
    isn't configured or the credentials fail to load — per the build spec's
    acceptance criterion that a missing GSC config must not crash the run."""
    if not credentials_path or not property_url:
        logger.warning("GSC not configured (GSC_CREDENTIALS_PATH / GSC_PROPERTY unset) — skipping that source.")
        return None
    try:
        return GSCProvider(credentials_path, property_url)
    except Exception as exc:  # noqa: BLE001 - deliberately broad, see docstring
        logger.warning("GSC provider failed to initialize (%s) — skipping that source.", exc)
        return None
