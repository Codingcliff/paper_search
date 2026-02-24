from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any
from urllib.parse import urlencode
from urllib.request import urlopen
import xml.etree.ElementTree as ET

from app.services.topics import topic_query

ARXIV_API_URL = "http://export.arxiv.org/api/query"
ARXIV_NS = {"atom": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}


@dataclass
class Paper:
    id: str
    title: str
    summary: str
    published: str
    updated: str
    authors: list[str]
    categories: list[str]
    primary_category: str
    abs_url: str
    pdf_url: str
    days_old: int
    source: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "summary": self.summary,
            "published": self.published,
            "updated": self.updated,
            "authors": self.authors,
            "categories": self.categories,
            "primary_category": self.primary_category,
            "abs_url": self.abs_url,
            "pdf_url": self.pdf_url,
            "days_old": self.days_old,
            "source": self.source,
        }


def _normalize_spaces(text: str) -> str:
    return " ".join(text.split())


def _build_search_query(topic: str, query: str) -> str:
    base = topic_query(topic, source="arxiv")
    cleaned = _normalize_spaces(query.strip())
    if not cleaned:
        return base
    # Keep user text broad so recall remains high for recent scan workflows.
    return f"({base}) AND all:\"{cleaned}\""


def _extract_pdf_url(entry: ET.Element, abs_url: str) -> str:
    for link in entry.findall("atom:link", ARXIV_NS):
        title = link.attrib.get("title", "")
        href = link.attrib.get("href", "")
        if title == "pdf" and href:
            return href
    if "/abs/" in abs_url:
        return abs_url.replace("/abs/", "/pdf/") + ".pdf"
    return abs_url


def _entry_to_paper(entry: ET.Element, max_age_days: int) -> Paper | None:
    raw_id = entry.findtext("atom:id", default="", namespaces=ARXIV_NS).strip()
    paper_id = raw_id.rsplit("/", 1)[-1]
    title = _normalize_spaces(entry.findtext("atom:title", default="", namespaces=ARXIV_NS))
    summary = _normalize_spaces(entry.findtext("atom:summary", default="", namespaces=ARXIV_NS))
    published_raw = entry.findtext("atom:published", default="", namespaces=ARXIV_NS).strip()
    updated_raw = entry.findtext("atom:updated", default="", namespaces=ARXIV_NS).strip()

    try:
        published_dt = datetime.fromisoformat(published_raw.replace("Z", "+00:00"))
    except ValueError:
        return None

    days_old = (datetime.now(timezone.utc) - published_dt).days
    if days_old > max_age_days:
        return None

    authors = [a.text.strip() for a in entry.findall("atom:author/atom:name", ARXIV_NS) if a.text]
    categories = [c.attrib.get("term", "").strip() for c in entry.findall("atom:category", ARXIV_NS)]
    categories = [c for c in categories if c]
    primary_node = entry.find("arxiv:primary_category", ARXIV_NS)
    primary_category = primary_node.attrib.get("term", "") if primary_node is not None else (categories[0] if categories else "")
    abs_url = raw_id
    pdf_url = _extract_pdf_url(entry, abs_url)

    return Paper(
        id=f"arxiv:{paper_id}",
        title=title,
        summary=summary,
        published=published_raw,
        updated=updated_raw,
        authors=authors,
        categories=categories,
        primary_category=primary_category,
        abs_url=abs_url,
        pdf_url=pdf_url,
        days_old=days_old,
        source="arxiv",
    )


def fetch_recent_papers(topic: str, query: str, limit: int = 40, days: int = 30) -> list[dict[str, Any]]:
    search_query = _build_search_query(topic, query)
    params = {
        "search_query": search_query,
        "start": 0,
        # Over-fetch slightly to preserve limit after age filtering.
        "max_results": max(min(limit * 3, 200), limit),
        "sortBy": "submittedDate",
        "sortOrder": "descending",
    }
    url = f"{ARXIV_API_URL}?{urlencode(params)}"

    with urlopen(url, timeout=15) as response:
        payload = response.read()

    root = ET.fromstring(payload)
    papers: list[Paper] = []
    for entry in root.findall("atom:entry", ARXIV_NS):
        paper = _entry_to_paper(entry, max_age_days=days)
        if paper is None:
            continue
        papers.append(paper)
        if len(papers) >= limit:
            break

    return [paper.to_dict() for paper in papers]


def published_within_last_week(papers: list[dict[str, Any]]) -> int:
    cutoff = datetime.now(timezone.utc) - timedelta(days=7)
    count = 0
    for paper in papers:
        published_raw = str(paper.get("published", ""))
        try:
            published_dt = datetime.fromisoformat(published_raw.replace("Z", "+00:00"))
        except ValueError:
            continue
        if published_dt >= cutoff:
            count += 1
    return count
