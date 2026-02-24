from __future__ import annotations

from datetime import datetime, timezone
import json
import re
from typing import Any
from urllib.parse import urlencode
from urllib.request import urlopen
import xml.etree.ElementTree as ET

from app.services.topics import topic_query


PUBMED_ESEARCH_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
PUBMED_ESUMMARY_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi"
PUBMED_EFETCH_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"


def _normalize_spaces(text: str) -> str:
    return " ".join(text.split())


def _build_search_query(topic: str, query: str) -> str:
    base = topic_query(topic, source="pubmed")
    cleaned = _normalize_spaces(query.strip())
    if not cleaned:
        return base
    return f"({base}) AND ({cleaned})"


def _fetch_json(url: str, params: dict[str, Any]) -> dict[str, Any]:
    query_url = f"{url}?{urlencode(params)}"
    with urlopen(query_url, timeout=20) as response:
        payload = response.read().decode("utf-8")
    return json.loads(payload)


def _fetch_xml(url: str, params: dict[str, Any]) -> ET.Element:
    query_url = f"{url}?{urlencode(params)}"
    with urlopen(query_url, timeout=20) as response:
        payload = response.read()
    return ET.fromstring(payload)


def _parse_pubmed_date(pubdate: str, sortpubdate: str) -> datetime | None:
    candidates = [_normalize_spaces(sortpubdate), _normalize_spaces(pubdate)]
    formats = (
        "%Y/%m/%d %H:%M",
        "%Y/%m/%d",
        "%Y-%m-%d",
        "%Y %b %d",
        "%Y %B %d",
        "%Y %b",
        "%Y %B",
        "%Y",
    )

    for raw in candidates:
        if not raw:
            continue
        cleaned = raw.replace(",", "")
        for fmt in formats:
            try:
                return datetime.strptime(cleaned, fmt).replace(tzinfo=timezone.utc)
            except ValueError:
                continue

        year_match = re.search(r"(19|20)\d{2}", cleaned)
        if year_match:
            return datetime(int(year_match.group(0)), 1, 1, tzinfo=timezone.utc)

    return None


def _extract_doi(record: dict[str, Any]) -> str:
    for item in record.get("articleids", []):
        if str(item.get("idtype", "")).lower() == "doi":
            value = str(item.get("value", "")).strip()
            if value:
                return value
    return ""


def _extract_authors(record: dict[str, Any]) -> list[str]:
    names: list[str] = []
    for author in record.get("authors", []):
        name = str(author.get("name", "")).strip()
        if name:
            names.append(name)
    return names


def _fetch_abstracts(pmids: list[str]) -> dict[str, str]:
    if not pmids:
        return {}

    root = _fetch_xml(
        PUBMED_EFETCH_URL,
        {
            "db": "pubmed",
            "id": ",".join(pmids),
            "retmode": "xml",
        },
    )
    abstracts: dict[str, str] = {}
    for article in root.findall(".//PubmedArticle"):
        pmid_node = article.find(".//PMID")
        if pmid_node is None or not pmid_node.text:
            continue
        pmid = pmid_node.text.strip()

        parts: list[str] = []
        for abstract_node in article.findall(".//Abstract/AbstractText"):
            text = _normalize_spaces("".join(abstract_node.itertext()))
            if not text:
                continue
            label = str(abstract_node.attrib.get("Label", "")).strip()
            if label:
                parts.append(f"{label}: {text}")
            else:
                parts.append(text)

        if parts:
            abstracts[pmid] = _normalize_spaces(" ".join(parts))

    return abstracts


def fetch_recent_papers(topic: str, query: str, limit: int = 40, days: int = 30) -> list[dict[str, Any]]:
    search_query = _build_search_query(topic, query)
    search_data = _fetch_json(
        PUBMED_ESEARCH_URL,
        {
            "db": "pubmed",
            "retmode": "json",
            "retmax": max(min(limit * 3, 200), limit),
            "sort": "pub date",
            "datetype": "pdat",
            "reldate": days,
            "term": search_query,
        },
    )
    pmids = search_data.get("esearchresult", {}).get("idlist", [])
    if not pmids:
        return []

    pmids = pmids[: max(min(limit * 3, 200), limit)]
    summary_data = _fetch_json(
        PUBMED_ESUMMARY_URL,
        {
            "db": "pubmed",
            "retmode": "json",
            "id": ",".join(pmids),
        },
    )
    abstracts = _fetch_abstracts(pmids)

    now = datetime.now(timezone.utc)
    rows: list[tuple[datetime, dict[str, Any]]] = []
    result = summary_data.get("result", {})
    for pmid in pmids:
        record = result.get(str(pmid), {})
        if not record:
            continue

        published_dt = _parse_pubmed_date(str(record.get("pubdate", "")), str(record.get("sortpubdate", "")))
        if published_dt is None:
            continue

        days_old = (now - published_dt).days
        if days_old > days:
            continue

        doi = _extract_doi(record)
        abs_url = f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/"
        pdf_or_full_text = f"https://doi.org/{doi}" if doi else abs_url
        journal = str(record.get("fulljournalname", "")).strip() or str(record.get("source", "")).strip() or "PubMed"
        title = _normalize_spaces(str(record.get("title", "")))
        summary = abstracts.get(str(pmid), "")
        if not summary:
            summary = "Abstract unavailable in quick fetch. Open PubMed for details."

        published_iso = published_dt.isoformat().replace("+00:00", "Z")
        rows.append(
            (
                published_dt,
                {
                    "id": f"pubmed:{pmid}",
                    "title": title,
                    "summary": summary,
                    "published": published_iso,
                    "updated": published_iso,
                    "authors": _extract_authors(record),
                    "categories": ["pubmed", journal],
                    "primary_category": journal,
                    "abs_url": abs_url,
                    "pdf_url": pdf_or_full_text,
                    "days_old": days_old,
                    "source": "pubmed",
                },
            )
        )

    rows.sort(key=lambda item: item[0], reverse=True)
    return [item for _, item in rows[:limit]]
