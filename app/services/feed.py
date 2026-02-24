from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from app.services import arxiv, pubmed
from app.services.topics import TOPIC_CATALOG


VALID_SOURCES = {"arxiv", "pubmed", "all"}


def _parse_published(raw: str) -> datetime:
    try:
        return datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return datetime(1970, 1, 1, tzinfo=timezone.utc)


def _split_limit(limit: int, topic: str) -> tuple[int, int]:
    preferred = TOPIC_CATALOG.get(topic, {}).get("preferred_source", "arxiv")
    if preferred == "pubmed":
        pubmed_limit = max(int(round(limit * 0.7)), 1)
        arxiv_limit = max(limit - pubmed_limit, 1)
    else:
        arxiv_limit = max(int(round(limit * 0.7)), 1)
        pubmed_limit = max(limit - arxiv_limit, 1)
    return arxiv_limit, pubmed_limit


def fetch_recent_papers(
    topic: str,
    query: str,
    limit: int = 40,
    days: int = 30,
    source: str = "arxiv",
) -> list[dict[str, Any]]:
    selected_source = source.lower().strip()
    if selected_source not in VALID_SOURCES:
        raise ValueError(f"Unsupported source '{source}'. Use one of: arxiv, pubmed, all.")

    rows: list[dict[str, Any]] = []
    errors: list[str] = []

    arxiv_limit, pubmed_limit = (limit, 0)
    if selected_source == "all":
        arxiv_limit, pubmed_limit = _split_limit(limit, topic)
    elif selected_source == "pubmed":
        arxiv_limit, pubmed_limit = (0, limit)

    if arxiv_limit > 0:
        try:
            rows.extend(arxiv.fetch_recent_papers(topic=topic, query=query, limit=arxiv_limit, days=days))
        except Exception as exc:  # noqa: BLE001
            errors.append(f"arXiv: {exc}")

    if pubmed_limit > 0:
        try:
            rows.extend(pubmed.fetch_recent_papers(topic=topic, query=query, limit=pubmed_limit, days=days))
        except Exception as exc:  # noqa: BLE001
            errors.append(f"PubMed: {exc}")

    if not rows and errors:
        raise RuntimeError("; ".join(errors))

    deduped: list[dict[str, Any]] = []
    seen: set[str] = set()
    for row in rows:
        fingerprint = f"{str(row.get('title', '')).strip().lower()}::{str(row.get('source', '')).lower()}"
        if not fingerprint.strip(":"):
            continue
        if fingerprint in seen:
            continue
        seen.add(fingerprint)
        deduped.append(row)

    deduped.sort(key=lambda item: _parse_published(str(item.get("published", ""))), reverse=True)
    return deduped[:limit]
