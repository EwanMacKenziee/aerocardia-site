from __future__ import annotations

import csv
import logging
import re
from datetime import datetime
from pathlib import Path

from scout.config import ComplianceConfig, Config
from scout.pipeline.compliance import FlaggedRow, classify_keyword, llm_flag_health_claim
from scout.pipeline.score import ClusterScore
from scout.providers.base import KeywordIdea

logger = logging.getLogger(__name__)


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug or "untitled"


def write_keywords_csv(path: Path, keywords: list[KeywordIdea], cluster_by_keyword: dict[str, str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(
            ["keyword", "cluster", "market", "volume", "cpc", "competition", "keyword_difficulty", "trend_12mo", "source"]
        )
        for kw in keywords:
            writer.writerow(
                [
                    kw.keyword,
                    cluster_by_keyword.get(kw.keyword.lower().strip(), ""),
                    kw.market,
                    kw.volume if kw.volume is not None else "",
                    kw.cpc if kw.cpc is not None else "",
                    kw.competition if kw.competition is not None else "",
                    kw.keyword_difficulty if kw.keyword_difficulty is not None else "",
                    ";".join(str(v) for v in kw.trend_12mo) if kw.trend_12mo else "",
                    kw.source,
                ]
            )


def write_gsc_queries_csv(path: Path, keywords: list[KeywordIdea]) -> None:
    """Raw Search Console queries, no DataForSEO/Anthropic involved — for the
    free `gsc-export` command. No volume/CPC/difficulty columns because
    nothing here ever calls an API that would provide them."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["query", "clicks", "impressions", "position"])
        for kw in keywords:
            writer.writerow(
                [
                    kw.keyword,
                    kw.clicks if kw.clicks is not None else "",
                    kw.impressions if kw.impressions is not None else "",
                    kw.position if kw.position is not None else "",
                ]
            )


def write_clusters_csv(path: Path, scores: list[ClusterScore]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "primary_keyword",
                "topic_label",
                "keyword_count",
                "total_volume",
                "avg_difficulty",
                "demand",
                "winnability",
                "relevance",
                "intent",
                "priority",
            ]
        )
        for s in scores:
            writer.writerow(
                [
                    s.cluster.primary_keyword,
                    s.cluster.topic_label,
                    len(s.cluster.keywords),
                    s.total_volume,
                    s.avg_difficulty,
                    s.demand,
                    s.winnability,
                    s.relevance,
                    s.intent,
                    s.priority,
                ]
            )


def write_flagged_csv(path: Path, flagged: list[FlaggedRow]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["keyword", "market", "source", "status", "matched_rule"])
        for row in flagged:
            writer.writerow([row.keyword, row.market, row.source, row.status, row.matched_rule])


def write_ads_themes(path: Path, keywords: list[KeywordIdea], count: int) -> None:
    from scout.pipeline.score import classify_intent

    path.parent.mkdir(parents=True, exist_ok=True)
    commercial = [kw for kw in keywords if classify_intent(kw.keyword) >= 0.8]
    commercial.sort(key=lambda kw: kw.volume or 0, reverse=True)
    seen: set[str] = set()
    lines: list[str] = []
    for kw in commercial:
        key = kw.keyword.lower().strip()
        if key in seen:
            continue
        seen.add(key)
        lines.append(kw.keyword)
        if len(lines) >= count:
            break
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + ("\n" if lines else ""))


_BRIEF_TOOL = {
    "name": "submit_brief",
    "description": "Submit a structured blog brief for one keyword cluster.",
    "input_schema": {
        "type": "object",
        "properties": {
            "working_title": {"type": "string"},
            "secondary_keyword": {"type": "string"},
            "search_intent": {"type": "string"},
            "reader": {"type": "string", "description": "Who is searching and what they want"},
            "angle": {"type": "string", "description": "Wellness-framing-only angle, one or two sentences"},
            "outline": {"type": "array", "items": {"type": "string"}, "description": "5-8 H2/H3 section headings"},
            "questions": {"type": "array", "items": {"type": "string"}},
            "compliance_notes": {"type": "array", "items": {"type": "string"}, "description": "Anything to avoid saying for this specific topic"},
        },
        "required": ["working_title", "secondary_keyword", "search_intent", "reader", "angle", "outline", "questions", "compliance_notes"],
    },
}

_BRIEF_PROMPT = """Draft a blog content brief for AeroCardia (ARO2), a pre-launch general-wellness \
VO2max/performance device. Primary keyword: "{primary_keyword}" (topic: {topic_label}).

Hard compliance rules for the angle, outline and questions — never violate these:
- Never say ARO2 diagnoses, detects, screens, treats, prevents, cures, or claims accuracy/superiority.
- Never mention ECG, arrhythmia, AFib, or irregular heartbeat.
- No mortality, longevity, or disease-risk claims (even if cited). "Longevity"/"healthspan" may only
  be used as audience/topic labels, never as an outcome the product or training delivers.
- No individual training or medical prescriptions.
- Wearables only "estimate" VO2max; never call them wrong/inaccurate without a citation.
- Frame everything as general wellness / performance for athletes and coaches, never a specific
  physiological benefit claim (e.g. "for athletes who care about heart health" is fine;
  "improves heart health" is not).
- No exaggeration words (powerful, amazing, fantastic, essential, game-changing), no guarantees,
  no "natural"/"naturally" framing, no "unique"/"only" unless verifiably true, no "need ARO2"
  (only "wants" or "may benefit from").

Product facts: {description} Does NOT do: {does_not}.

Other keywords in this cluster: {other_keywords}

Produce a working title, a secondary keyword from the cluster, search intent, who is searching \
and what they want, a compliant angle, a 5-8 section H2/H3 outline, People-Also-Ask-style \
questions to answer, and compliance notes specific to this topic."""


def draft_brief(score: ClusterScore, config: Config, compliance_cfg: ComplianceConfig, client, model: str) -> dict | None:
    """Drafts a brief via the LLM, then runs the two-part compliance gate
    from spec section 7: the word lists (checked here, defense-in-depth,
    against the rendered angle+outline+questions text) and the LLM health-
    claim check. Returns None if either gate fails."""
    other_keywords = [k for k in score.cluster.keywords if k != score.cluster.primary_keyword][:8]
    prompt = _BRIEF_PROMPT.format(
        primary_keyword=score.cluster.primary_keyword,
        topic_label=score.cluster.topic_label,
        description=config.product_facts.description,
        does_not=", ".join(config.product_facts.does_not),
        other_keywords=", ".join(other_keywords) or "(none)",
    )
    message = client.messages.create(
        model=model,
        max_tokens=2048,
        tools=[_BRIEF_TOOL],
        tool_choice={"type": "tool", "name": "submit_brief"},
        messages=[{"role": "user", "content": prompt}],
    )
    brief = None
    for block in message.content:
        if getattr(block, "type", None) == "tool_use" and block.name == "submit_brief":
            brief = block.input
            break
    if brief is None:
        return None

    checkable_text = " ".join(
        [brief.get("angle", ""), " ".join(brief.get("outline", [])), " ".join(brief.get("questions", []))]
    )
    verdict = classify_keyword(checkable_text, compliance_cfg)
    if verdict.status == "blocked":
        logger.warning(
            "Brief for '%s' dropped: generated angle/outline hit blocklist term '%s'",
            score.cluster.primary_keyword,
            verdict.matched_rule,
        )
        return None

    if llm_flag_health_claim(brief.get("angle", ""), client, model):
        logger.warning("Brief for '%s' dropped: LLM flagged the angle as a health claim", score.cluster.primary_keyword)
        return None

    return brief


def render_brief_markdown(score: ClusterScore, brief: dict, config: Config) -> str:
    links = "\n".join(f"- [{l.title}]({l.url})" for l in config.internal_links)
    outline = "\n".join(f"- {line}" for line in brief["outline"])
    questions = "\n".join(f"- {q}" for q in brief["questions"])
    notes = "\n".join(f"- {n}" for n in brief["compliance_notes"])
    notes_block = notes or "- Standard disclaimer applies; no diagnostic/clinical language."
    return f"""# {brief['working_title']}
Primary keyword: {score.cluster.primary_keyword} | Secondary: {brief['secondary_keyword']} | Combined volume: {score.total_volume} | Avg KD: {score.avg_difficulty}
Search intent: {brief['search_intent']}

Reader: {brief['reader']}

Angle: {brief['angle']}

Outline:
{outline}

Questions to answer:
{questions}

Internal links:
{links}

Compliance notes:
{notes_block}
"""


def write_briefs(
    out_dir: Path,
    scores: list[ClusterScore],
    config: Config,
    compliance_cfg: ComplianceConfig,
    client,
    model: str,
) -> tuple[int, list[FlaggedRow]]:
    briefs_dir = out_dir / "briefs"
    briefs_dir.mkdir(parents=True, exist_ok=True)
    written = 0
    dropped: list[FlaggedRow] = []
    for score in scores:
        if written >= config.output.top_n_briefs:
            break
        brief = draft_brief(score, config, compliance_cfg, client, model)
        if brief is None:
            dropped.append(
                FlaggedRow(
                    keyword=score.cluster.primary_keyword,
                    market="",
                    source="brief_angle",
                    status="review",
                    matched_rule="llm_or_wordlist_health_claim_in_generated_brief",
                )
            )
            continue
        slug = _slugify(brief["working_title"])
        (briefs_dir / f"{slug}.md").write_text(render_brief_markdown(score, brief, config), encoding="utf-8")
        written += 1
    return written, dropped


def write_run_log(
    path: Path,
    params: dict,
    api_calls: int,
    cache_hits: int,
    estimated_spend_usd: float,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(f"Keyword Scout run — {datetime.now().isoformat(timespec='seconds')}\n")
        f.write("Parameters:\n")
        for k, v in params.items():
            f.write(f"  {k}: {v}\n")
        f.write(f"API calls made: {api_calls}\n")
        f.write(f"Cache hits: {cache_hits}\n")
        f.write(f"Estimated spend: ${estimated_spend_usd:.4f}\n")
