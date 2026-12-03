# Keyword Scout

Turns seed terms and competitor domains into ranked keyword clusters and
ready-to-write blog briefs for aerocardia.com — with a compliance filter that
keeps ARO2's general-wellness positioning out of diagnostic/clinical
language automatically. Full spec: see the build spec this was generated
from (Dec 2026, owner: Ewan MacKenzie).

## Setup

```powershell
cd keyword-scout
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
copy .env.example .env
```

Fill in `.env`:
- `DATAFORSEO_LOGIN` / `DATAFORSEO_PASSWORD` — required for `run` (volumes, competitor keywords, enrichment).
- `ANTHROPIC_API_KEY` — required for `run` (clustering, relevance scoring, brief drafting).
- `GSC_CREDENTIALS_PATH` / `GSC_PROPERTY` — optional. If either is unset, Search Console is skipped with a warning; nothing crashes.

## Usage

```powershell
scout run --seeds seeds.yaml --competitors vo2master.com,pnoe.com --top 15
scout run --gsc-only
scout estimate --seeds seeds.yaml
scout cache clear
scout gsc-export --days 90
```

Outputs land in `out/<run-date>/`: `keywords.csv`, `clusters.csv`,
`flagged.csv`, `briefs/<slug>.md`, `ads_themes.txt`, `run.log`.

### Free path: `scout gsc-export`

`run` always calls DataForSEO (volumes/CPC/difficulty) and Anthropic
(clustering, scoring, briefs) — both paid, even in `--gsc-only` mode, since
GSC queries still get enriched and clustered. `gsc-export` is the actual
$0 option: it pulls aerocardia.com's own Search Console queries, runs them
through the free compliance word-list filter (pure Python, no API calls),
and writes `out/<date>/gsc_queries.csv` (query/clicks/impressions/position
— no volume or difficulty, since nothing here can provide that) plus
`gsc_flagged.csv`. No clustering, scoring, or briefs. Needs only
`GSC_CREDENTIALS_PATH` / `GSC_PROPERTY` in `.env`.

## How compliance works

`compliance.yaml` holds two word lists (case-insensitive, substring match —
see `scout/pipeline/compliance.py`):

- **blocked** — excluded from clustering/scoring/briefs, always logged to `flagged.csv`, never silently dropped.
- **review** — stays in the pipeline but is also logged to `flagged.csv` for a human to check.

A generated brief's angle also has to clear an LLM health-claim check
(`llm_flag_health_claim`) and a second word-list pass over the rendered
angle/outline/questions before it's written — if either fails, the brief is
dropped and the cluster is logged to `flagged.csv` instead.

This list is specific to ad/keyword targeting; it's deliberately narrower
than, but meant to stay consistent with, the editorial rules in the site's
`CLAUDE.md` and `Device-Advertising-Avoid-List.md`.

## Known gaps / things to verify before a real run

- **DataForSEO field names** ([VERIFY] markers in `scout/providers/dataforseo.py` and `config.yaml`): the two Labs endpoints (`keyword_ideas`, `ranked_keywords`) are confirmed against the live docs as of Dec 2026. The bulk `search_volume` endpoint path and the per-call price estimates used by `scout estimate` are not confirmed against a live response — check both before trusting `estimate`'s ±20% accuracy or a real `run`.
- **Pricing in `config.yaml` / `dataforseo.py`** is a placeholder; replace with the account's actual rate card.
- **Intent classification** (`scout/pipeline/score.py::classify_intent`) is a lexical heuristic, not from the spec. Revisit if it misclassifies often.
- No French/Quebec support (explicitly out of scope for v1 in the spec).
- No rank tracking, no Google Ads push, no auto-publish to the blog (out of scope for v1).

## Open questions from the spec (unresolved)

- Monthly API budget cap: a placeholder of $25/run is set in `config.yaml` — confirm the real number.
- Should the blocklist get a legal/Health Canada advertising review?
- Where should `out/` actually live long-term (this repo vs. Notion vs. a separate repo)? Currently: this repo, git-ignored.
