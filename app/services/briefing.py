from __future__ import annotations

from collections import Counter
import re


KEYWORDS_BY_TOPIC = {
    "cv": ["detection", "segmentation", "video", "3d", "vision-language", "generation"],
    "ai": ["reasoning", "agent", "planning", "alignment", "optimization", "generalization"],
    "ml": ["scaling", "efficiency", "transfer", "distillation", "robustness", "benchmark"],
    "nlp": ["reasoning", "instruction", "retrieval", "multilingual", "hallucination", "alignment"],
    "llm": ["reasoning", "tool use", "agent", "rag", "alignment", "test-time"],
    "multimodal": ["vision-language", "audio", "video", "grounding", "agent", "embodied"],
    "agents": ["planning", "tool use", "memory", "workflow", "autonomy", "evaluation"],
    "robotics": ["policy", "control", "embodied", "sim2real", "grasping", "navigation"],
    "alt_splicing_cancer": ["alternative splicing", "isoform", "tumor", "oncogenic", "spliceosome", "neoantigen"],
    "spliceosome_mutations": ["sf3b1", "u2af1", "srsf2", "zrsr2", "spliceosome", "mutation"],
    "splicing_therapeutics": ["splice switching", "antisense", "rna therapeutic", "targeted therapy", "oncology"],
    "splicing_neoantigen": ["neoantigen", "immunotherapy", "t-cell", "checkpoint", "splicing-derived"],
    "single_cell_splicing": ["single-cell", "isoform", "tumor microenvironment", "cell state", "transcriptomics"],
    "rbp_splicing_cancer": ["rna-binding protein", "hnrnp", "sr protein", "splicing", "cancer"],
}

BIO_TOPICS = {
    "alt_splicing_cancer",
    "spliceosome_mutations",
    "splicing_therapeutics",
    "splicing_neoantigen",
    "single_cell_splicing",
    "rbp_splicing_cancer",
}


def _split_sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    return [p.strip() for p in parts if p.strip()]


def _extract_contribution(summary: str) -> str:
    sent = _split_sentences(summary)
    if not sent:
        return "Contribution is not explicit in abstract."
    for line in sent:
        lowered = line.lower()
        if any(k in lowered for k in ("we propose", "we present", "we introduce", "our method")):
            return line
    return sent[0]


def _extract_evidence(summary: str) -> str:
    sent = _split_sentences(summary)
    for line in sent:
        lowered = line.lower()
        if any(
            k in lowered
            for k in (
                "outperform",
                "improve",
                "state-of-the-art",
                "sota",
                "results show",
                "significant",
                "hazard ratio",
                "progression-free survival",
                "overall survival",
                "validated",
            )
        ):
            return line
    return "No clear quantitative claim found in abstract."


def _extract_risk(summary: str) -> str:
    sent = _split_sentences(summary)
    for line in sent:
        lowered = line.lower()
        if any(k in lowered for k in ("limitation", "however", "challenge", "future work", "costly")):
            return line
    return "Limitations are not explicit in abstract."


def _paper_priority_score(paper: dict, topic: str) -> float:
    summary = str(paper.get("summary", "")).lower()
    title = str(paper.get("title", "")).lower()
    text = f"{title} {summary}"
    days_old = max(int(paper.get("days_old", 30)), 0)
    freshness = 1.0 / (1 + days_old)
    topic_kw = KEYWORDS_BY_TOPIC.get(topic, KEYWORDS_BY_TOPIC["ai"])
    keyword_hits = sum(1 for kw in topic_kw if kw in text)
    return freshness * 5.0 + keyword_hits


def summarize_compare_view(papers: list[dict]) -> dict:
    rows = []
    for paper in papers:
        summary = str(paper.get("summary", ""))
        rows.append(
            {
                "id": str(paper.get("id", "")),
                "title": str(paper.get("title", "")),
                "contribution": _extract_contribution(summary),
                "evidence": _extract_evidence(summary),
                "risk_or_gap": _extract_risk(summary),
            }
        )

    overlap = Counter()
    for row in rows:
        words = re.findall(r"[a-zA-Z][a-zA-Z\-]{3,}", row["title"].lower())
        for w in set(words):
            if w in {"with", "from", "using", "vision", "language", "model"}:
                continue
            overlap[w] += 1

    shared_terms = [word for word, count in overlap.items() if count >= 2][:8]
    return {"rows": rows, "shared_terms": shared_terms}


def build_briefing(papers: list[dict], topic: str) -> dict:
    if not papers:
        return {
            "headline": "No papers found for this filter window.",
            "must_reads": [],
            "themes": [],
            "blind_spots": ["Widen your query or increase time window (days)."],
        }

    ranked = sorted(papers, key=lambda p: _paper_priority_score(p, topic), reverse=True)
    must_reads = []
    for paper in ranked[:5]:
        summary = str(paper.get("summary", ""))
        contribution = _extract_contribution(summary)
        must_reads.append(
            {
                "id": paper.get("id", ""),
                "title": paper.get("title", ""),
                "published": paper.get("published", ""),
                "why_it_matters": contribution,
                "pdf_url": paper.get("pdf_url", ""),
            }
        )

    key_terms = Counter()
    for paper in papers:
        text = f"{paper.get('title', '')} {paper.get('summary', '')}".lower()
        for kw in KEYWORDS_BY_TOPIC.get(topic, KEYWORDS_BY_TOPIC["ai"]):
            if kw in text:
                key_terms[kw] += 1

    themes = [f"{kw}: present in {count} papers." for kw, count in key_terms.most_common(5)]
    if not themes:
        themes = ["Topic signals are diffuse; no single dominant theme yet."]

    blind_spots = []
    if topic in BIO_TOPICS:
        if key_terms.get("single-cell", 0) <= 1:
            blind_spots.append("Single-cell or cell-state resolution is limited in this snapshot.")
        if key_terms.get("neoantigen", 0) <= 1 and key_terms.get("immunotherapy", 0) <= 1:
            blind_spots.append("Immune relevance is under-explained across current abstracts.")
        if not blind_spots:
            blind_spots.append("Check cohort size, validation strategy, and mechanistic depth in full text.")
    else:
        if key_terms.get("evaluation", 0) <= 1:
            blind_spots.append("Limited evaluation discussion in recent abstracts.")
        if key_terms.get("efficiency", 0) <= 1:
            blind_spots.append("Efficiency/cost tradeoff is under-reported.")
        if not blind_spots:
            blind_spots.append("Look deeper into reproducibility claims in full papers.")

    headline = f"{len(papers)} fresh papers scanned. Top momentum is around {themes[0].split(':', 1)[0]}."
    return {
        "headline": headline,
        "must_reads": must_reads,
        "themes": themes,
        "blind_spots": blind_spots,
    }
