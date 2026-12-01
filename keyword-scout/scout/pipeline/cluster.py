from __future__ import annotations

from pydantic import BaseModel


class Cluster(BaseModel):
    topic_label: str
    primary_keyword: str
    keywords: list[str]


def _submit_clusters_tool() -> dict:
    return {
        "name": "submit_clusters",
        "description": "Submit topic clusters for this batch of keywords.",
        "input_schema": {
            "type": "object",
            "properties": {
                "clusters": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "topic_label": {"type": "string", "description": "Short topic name, e.g. 'VO2 max at home'"},
                            "primary_keyword": {"type": "string", "description": "The clearest, highest-intent keyword in this cluster"},
                            "keywords": {"type": "array", "items": {"type": "string"}},
                        },
                        "required": ["topic_label", "primary_keyword", "keywords"],
                    },
                }
            },
            "required": ["clusters"],
        },
    }


_CLUSTER_PROMPT = """Group these search keywords into topic clusters for a blog content plan \
for a general-wellness endurance/VO2max device company. Each cluster needs one primary \
keyword (the clearest, most natural phrasing a reader would search) and a short topic_label. \
Every keyword below must appear in exactly one cluster — don't drop any, don't invent new ones.

Keywords:
{keyword_list}"""


def _cluster_batch(keywords: list[str], client, model: str) -> list[dict]:
    prompt = _CLUSTER_PROMPT.format(keyword_list="\n".join(f"- {k}" for k in keywords))
    message = client.messages.create(
        model=model,
        max_tokens=4096,
        tools=[_submit_clusters_tool()],
        tool_choice={"type": "tool", "name": "submit_clusters"},
        messages=[{"role": "user", "content": prompt}],
    )
    for block in message.content:
        if getattr(block, "type", None) == "tool_use" and block.name == "submit_clusters":
            return block.input.get("clusters", [])
    return []


def _dedupe_cluster_membership(raw_clusters: list[dict]) -> list[Cluster]:
    """Enforce the acceptance criterion that no keyword appears in more than
    one cluster: first assignment wins, later duplicates are dropped from
    their cluster. A cluster left with no keywords is dropped."""
    seen: set[str] = set()
    clusters: list[Cluster] = []
    for rc in raw_clusters:
        kept_keywords = []
        for kw in rc.get("keywords", []):
            key = kw.lower().strip()
            if not key or key in seen:
                continue
            seen.add(key)
            kept_keywords.append(kw)
        if not kept_keywords:
            continue
        primary = rc.get("primary_keyword") or kept_keywords[0]
        if primary.lower().strip() not in {k.lower().strip() for k in kept_keywords}:
            primary = kept_keywords[0]
        clusters.append(Cluster(topic_label=rc.get("topic_label", primary), primary_keyword=primary, keywords=kept_keywords))
    return clusters


def cluster_keywords(unique_keywords: list[str], client, model: str, batch_size: int = 40) -> list[Cluster]:
    raw: list[dict] = []
    for i in range(0, len(unique_keywords), batch_size):
        batch = unique_keywords[i : i + batch_size]
        raw += _cluster_batch(batch, client, model)
    return _dedupe_cluster_membership(raw)
