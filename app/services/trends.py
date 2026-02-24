from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
from math import log1p, sqrt
import re


STOPWORDS = {
    "the",
    "and",
    "for",
    "with",
    "that",
    "this",
    "from",
    "using",
    "into",
    "via",
    "towards",
    "toward",
    "their",
    "our",
    "your",
    "you",
    "they",
    "are",
    "were",
    "was",
    "have",
    "has",
    "had",
    "can",
    "may",
    "new",
    "based",
    "learning",
    "model",
    "models",
    "method",
    "methods",
    "approach",
    "approaches",
    "paper",
    "show",
    "shows",
    "results",
    "result",
    "state",
    "art",
    "sota",
    "benchmark",
    "data",
    "dataset",
    "datasets",
    "task",
    "tasks",
    "analysis",
    "study",
    "under",
    "over",
    "than",
    "when",
    "where",
    "what",
    "which",
    "while",
    "novel",
    "propose",
    "proposes",
    "present",
    "presents",
    "introduce",
    "introduces",
    "improve",
    "improves",
    "improved",
    "achieve",
    "achieves",
    "demonstrate",
    "demonstrates",
    "framework",
    "system",
    "evaluation",
    "experiments",
    "performance",
    "efficient",
    "effectively",
    "effectiveness",
    "different",
    "several",
    "across",
    "through",
    "between",
    "within",
    "without",
    "further",
    "large",
    "small",
    "high",
    "low",
    "problem",
    "problems",
    "setting",
    "settings",
    "domain",
    "domains",
}

GENERIC_AI_TERMS = {
    "artificial",
    "intelligence",
    "deep",
    "neural",
    "network",
    "networks",
    "algorithm",
    "algorithms",
    "pipeline",
    "pipelines",
    "representation",
    "representations",
    "pretraining",
    "pre-trained",
    "finetuning",
    "fine-tuning",
    "supervised",
    "unsupervised",
    "self-supervised",
    "few-shot",
    "zero-shot",
    "accuracy",
    "loss",
    "objective",
    "optimization",
    "generalization",
}

ALIASES = {
    "vlm": "vlm",
    "vision-language-model": "vision-language",
    "vision-language models": "vision-language",
    "llms": "llm",
    "large-language-model": "llm",
    "transformers": "transformer",
    "diffusion-models": "diffusion",
    "agents": "agent",
    "vision language": "vision-language",
    "retrieval-augmented-generation": "retrieval augmented generation",
    "retrieval-augmented generation": "retrieval augmented generation",
    "chain-of-thought": "chain of thought",
    "mixture-of-experts": "mixture of experts",
    "alternative-splicing": "alternative splicing",
    "splice-switching": "splice switching",
    "rna-binding": "rna binding",
    "single-cell": "single cell",
}

PRIORITY_PHRASES = (
    "world model",
    "test-time scaling",
    "reasoning model",
    "video generation",
    "diffusion transformer",
    "embodied agent",
    "text to image",
    "vision language",
    "mixture of experts",
    "retrieval augmented generation",
    "tool calling",
    "3d gaussian splatting",
    "diffusion policy",
    "vision-language",
    "video understanding",
    "visual grounding",
    "chain of thought",
    "speculative decoding",
    "preference optimization",
    "direct preference optimization",
    "reward model",
    "planning with llm",
    "embodied reasoning",
    "slam",
    "sim2real",
    "in-context learning",
    "long-context reasoning",
    "test-time compute",
    "reasoning trace",
    "alternative splicing",
    "spliceosome mutation",
    "isoform switching",
    "intron retention",
    "exon skipping",
    "splicing factor",
    "rna binding protein",
    "splice switching",
    "single cell",
    "tumor microenvironment",
    "splicing-derived neoantigen",
)

NORMALIZED_PATTERNS = (
    (r"\bretrieval[-\s]augmented\s+(generation|reasoning)\b", "retrieval augmented generation"),
    (r"\btest[-\s]time\s+(scaling|compute|adaptation)\b", "test-time scaling"),
    (r"\bvision[-\s]language\b", "vision-language"),
    (r"\b3d\s+gaussian\s+splatting\b", "3d gaussian splatting"),
    (r"\bmixture[-\s]of[-\s]experts\b", "mixture of experts"),
    (r"\bdirect\s+preference\s+optimization\b", "direct preference optimization"),
    (r"\bchain[-\s]of[-\s]thought\b", "chain of thought"),
    (r"\bspeculative\s+decoding\b", "speculative decoding"),
    (r"\bdiffusion\s+transformer\b", "diffusion transformer"),
    (r"\bdiffusion\s+policy\b", "diffusion policy"),
    (r"\balternative[-\s]splicing\b", "alternative splicing"),
    (r"\bspliceosome\s+mutation(s)?\b", "spliceosome mutation"),
    (r"\bisoform\s+switching\b", "isoform switching"),
    (r"\bintron\s+retention\b", "intron retention"),
    (r"\bexon\s+skipping\b", "exon skipping"),
    (r"\bsplicing[-\s]factor\b", "splicing factor"),
    (r"\brna[-\s]binding\s+protein(s)?\b", "rna binding protein"),
    (r"\bsplice[-\s]switching\b", "splice switching"),
    (r"\bsingle[-\s]cell\b", "single cell"),
    (r"\btumou?r\s+microenvironment\b", "tumor microenvironment"),
    (r"\bsplicing[-\s]derived\s+neoantigen\b", "splicing-derived neoantigen"),
)

ALLOWED_SINGLE_TOKENS = {
    "llm",
    "vlm",
    "rag",
    "moe",
    "lora",
    "rlhf",
    "nerf",
    "dit",
    "vit",
    "sam",
    "slam",
    "mamba",
    "diffusion",
    "transformer",
    "sf3b1",
    "u2af1",
    "srsf2",
    "zrsr2",
    "circrna",
    "snrna",
}

TECH_MARKERS = {
    "reasoning",
    "agent",
    "retrieval",
    "diffusion",
    "vision",
    "language",
    "video",
    "embodied",
    "policy",
    "grounding",
    "splatting",
    "transformer",
    "alignment",
    "decoding",
    "tool",
    "splicing",
    "spliceosome",
    "isoform",
    "exon",
    "intron",
    "neoantigen",
    "oncogenic",
    "tumor",
    "cancer",
    "rna",
    "transcript",
    "microenvironment",
    "sf3b1",
    "u2af1",
    "srsf2",
    "zrsr2",
}


def _normalize_token(token: str) -> str:
    token = token.lower().strip("-_ ")
    token = ALIASES.get(token, token)
    if len(token) < 3:
        return ""
    if token in STOPWORDS or token in GENERIC_AI_TERMS:
        return ""
    return token


def _tokenize(text: str) -> list[str]:
    raw_tokens = re.findall(r"[a-zA-Z][a-zA-Z0-9\-]{2,}", text.lower())
    return [tok for tok in (_normalize_token(t) for t in raw_tokens) if tok]


def _has_technical_signal(words: list[str], phrase: str) -> bool:
    if phrase in PRIORITY_PHRASES:
        return True
    if any(word in TECH_MARKERS for word in words):
        return True
    if any(word in ALLOWED_SINGLE_TOKENS for word in words):
        return True
    if any("-" in word for word in words):
        return True
    return False


def _is_generic_phrase(term: str) -> bool:
    words = [w for w in term.replace("-", " ").split() if w]
    if not words:
        return True
    if len(words) == 1 and words[0] not in ALLOWED_SINGLE_TOKENS:
        return True
    specific_words = [w for w in words if w not in STOPWORDS and w not in GENERIC_AI_TERMS]
    return len(specific_words) == 0


def _extract_keyword_candidates(text: str) -> set[str]:
    lowered = text.lower()
    candidates: set[str] = set()

    for pattern, canonical in NORMALIZED_PATTERNS:
        if re.search(pattern, lowered):
            candidates.add(canonical)

    for phrase in PRIORITY_PHRASES:
        if phrase in lowered:
            candidates.add(phrase)

    raw_words = re.findall(r"[a-zA-Z][a-zA-Z0-9\-]{1,}", lowered)
    for n in (2,):
        for idx in range(0, len(raw_words) - n + 1):
            normalized_words: list[str] = []
            valid = True
            for raw_word in raw_words[idx : idx + n]:
                normalized = _normalize_token(raw_word)
                if not normalized:
                    valid = False
                    break
                normalized_words.append(normalized)
            if not valid:
                continue
            phrase = " ".join(normalized_words)
            if _is_generic_phrase(phrase):
                continue
            if not _has_technical_signal(normalized_words, phrase):
                continue
            candidates.add(phrase)

    tokens = _tokenize(lowered)
    for token in tokens:
        if token in ALLOWED_SINGLE_TOKENS:
            candidates.add(token)

    for acronym in re.findall(r"\b[A-Za-z]{2,6}\b", text):
        lowered_acr = acronym.lower()
        if lowered_acr in ALLOWED_SINGLE_TOKENS:
            candidates.add(lowered_acr)

    normalized = {ALIASES.get(term, term) for term in candidates}
    return {term for term in normalized if not _is_generic_phrase(term)}


def _specificity_bonus(term: str) -> float:
    words = [w for w in term.replace("-", " ").split() if w]
    bonus = 1.0
    if len(words) >= 2:
        bonus *= 1.35
    if "-" in term:
        bonus *= 1.1
    if any(marker in term for marker in TECH_MARKERS):
        bonus *= 1.15
    if len(words) == 1 and term in ALLOWED_SINGLE_TOKENS:
        bonus *= 1.08
    return bonus


def _parse_published_date(raw: str) -> datetime | None:
    try:
        return datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return None


def _paper_weight(days_old: int) -> float:
    # Simple freshness bias: newer papers should influence trend ranking more.
    return 1.0 / sqrt(max(days_old, 1))


def build_trend_report(papers: list[dict], top_n: int = 12) -> dict:
    if not papers:
        return {
            "top_terms": [],
            "top_categories": [],
            "daily_volume": [],
            "signals": ["No papers found for current filters."],
        }

    weighted = Counter()
    support_counts = Counter()
    recent_counts = Counter()
    old_counts = Counter()
    category_counts = Counter()
    by_day = Counter()

    now = datetime.now(timezone.utc)
    for paper in papers:
        title = str(paper.get("title", ""))
        summary = str(paper.get("summary", ""))
        text = f"{title}. {summary}"
        days_old = int(paper.get("days_old", 999))
        weight = _paper_weight(days_old)
        candidates = _extract_keyword_candidates(text)

        for term in candidates:
            priority_boost = 1.6 if term in PRIORITY_PHRASES else 1.0
            weighted[term] += weight * priority_boost
            support_counts[term] += 1
            if days_old <= 10:
                recent_counts[term] += 1
            else:
                old_counts[term] += 1

        primary = str(paper.get("primary_category", "")).strip()
        if primary:
            category_counts[primary] += 1

        published = _parse_published_date(str(paper.get("published", "")))
        if published:
            age = (now - published).days
            if age >= 0:
                by_day[published.date().isoformat()] += 1

    rows = []
    for term, base_score in weighted.items():
        recent = recent_counts.get(term, 0)
        older = old_counts.get(term, 0)
        support = support_counts.get(term, 0)
        if support < 2 and term not in PRIORITY_PHRASES:
            continue

        momentum = (recent + 1.0) / (older + 1.0)
        coverage = 1.0 + (log1p(support) / 2.5)
        signal_score = base_score * momentum * coverage * _specificity_bonus(term)
        rows.append(
            {
                "term": term,
                "score": round(signal_score, 3),
                "momentum": round(momentum, 2),
                "recent_hits": recent,
                "support": support,
            }
        )

    rows.sort(key=lambda item: (item["score"], item["recent_hits"], item["support"]), reverse=True)
    top_terms = rows[:top_n]

    top_categories = [{"category": k, "count": v} for k, v in category_counts.most_common(8)]
    daily_volume = [{"date": day, "count": count} for day, count in sorted(by_day.items())]

    signals: list[str] = []
    if top_terms:
        hottest = top_terms[0]["term"]
        signals.append(f"Hottest concept right now: {hottest}.")
    if len(top_terms) > 1:
        fast = max(top_terms, key=lambda item: item["momentum"])
        signals.append(f"Fastest momentum: {fast['term']} (x{fast['momentum']}).")
    if category_counts:
        top_category, top_count = category_counts.most_common(1)[0]
        signals.append(f"Dominant arXiv category: {top_category} ({top_count} papers).")

    return {
        "top_terms": top_terms,
        "top_categories": top_categories,
        "daily_volume": daily_volume,
        "signals": signals,
    }
