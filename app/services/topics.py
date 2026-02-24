from __future__ import annotations

TOPIC_CATALOG: dict[str, dict[str, str]] = {
    "ai": {
        "label": "General AI",
        "arxiv_query": "cat:cs.AI",
        "pubmed_query": "(artificial intelligence[Title/Abstract] OR machine learning[Title/Abstract])",
        "preferred_source": "arxiv",
    },
    "cv": {
        "label": "Computer Vision",
        "arxiv_query": "cat:cs.CV",
        "pubmed_query": "(computer vision[Title/Abstract] OR medical image analysis[Title/Abstract])",
        "preferred_source": "arxiv",
    },
    "ml": {
        "label": "Machine Learning",
        "arxiv_query": "cat:cs.LG",
        "pubmed_query": "(machine learning[Title/Abstract] OR deep learning[Title/Abstract])",
        "preferred_source": "arxiv",
    },
    "nlp": {
        "label": "NLP",
        "arxiv_query": "cat:cs.CL",
        "pubmed_query": "(natural language processing[Title/Abstract] OR large language model[Title/Abstract])",
        "preferred_source": "arxiv",
    },
    "agents": {
        "label": "AI Agents",
        "arxiv_query": "(cat:cs.AI OR cat:cs.MA) AND (all:agent OR all:tool-use)",
        "pubmed_query": "(autonomous agent[Title/Abstract] OR clinical decision support[Title/Abstract])",
        "preferred_source": "arxiv",
    },
    "llm": {
        "label": "LLMs",
        "arxiv_query": "(cat:cs.CL OR cat:cs.AI OR cat:cs.LG) AND (all:\"large language model\" OR all:LLM)",
        "pubmed_query": "(large language model[Title/Abstract] OR foundation model[Title/Abstract])",
        "preferred_source": "arxiv",
    },
    "multimodal": {
        "label": "Multimodal",
        "arxiv_query": "(cat:cs.CV OR cat:cs.CL OR cat:cs.AI) AND (all:multimodal OR all:\"vision language\")",
        "pubmed_query": "(multimodal[Title/Abstract] AND (image[Title/Abstract] OR text[Title/Abstract]))",
        "preferred_source": "arxiv",
    },
    "robotics": {
        "label": "Robotics",
        "arxiv_query": "cat:cs.RO",
        "pubmed_query": "(robotics[Title/Abstract] OR robotic surgery[Title/Abstract])",
        "preferred_source": "arxiv",
    },
    "alt_splicing_cancer": {
        "label": "Alternative Splicing in Cancer",
        "arxiv_query": "(cat:q-bio.GN OR cat:q-bio.BM OR cat:q-bio.CB) AND (all:\"alternative splicing\" AND all:cancer)",
        "pubmed_query": "((\"Alternative Splicing\"[MeSH Terms] OR \"alternative splicing\"[Title/Abstract]) AND (\"Neoplasms\"[MeSH Terms] OR cancer[Title/Abstract] OR tumor[Title/Abstract]))",
        "preferred_source": "pubmed",
    },
    "spliceosome_mutations": {
        "label": "Spliceosome Mutations (SF3B1/U2AF1/SRSF2)",
        "arxiv_query": "(cat:q-bio.GN OR cat:q-bio.BM) AND (all:SF3B1 OR all:U2AF1 OR all:SRSF2 OR all:spliceosome)",
        "pubmed_query": "((SF3B1[Title/Abstract] OR U2AF1[Title/Abstract] OR SRSF2[Title/Abstract] OR ZRSR2[Title/Abstract]) AND (spliceosome[Title/Abstract] OR splicing[Title/Abstract]) AND (cancer[Title/Abstract] OR leukemia[Title/Abstract] OR tumor[Title/Abstract]))",
        "preferred_source": "pubmed",
    },
    "splicing_therapeutics": {
        "label": "Splicing Therapeutics in Oncology",
        "arxiv_query": "(cat:q-bio.BM OR cat:q-bio.GN) AND (all:splicing AND (all:therapeutic OR all:antisense))",
        "pubmed_query": "((splicing[Title/Abstract]) AND (antisense oligonucleotide[Title/Abstract] OR splice-switching[Title/Abstract] OR RNA therapeutic[Title/Abstract]) AND (cancer[Title/Abstract] OR oncology[Title/Abstract]))",
        "preferred_source": "pubmed",
    },
    "splicing_neoantigen": {
        "label": "Splicing-Derived Neoantigens & Immunotherapy",
        "arxiv_query": "(cat:q-bio.BM OR cat:q-bio.GN) AND (all:neoantigen AND all:splicing)",
        "pubmed_query": "((neoantigen[Title/Abstract] OR \"splicing-derived neoantigen\"[Title/Abstract]) AND (splicing[Title/Abstract]) AND (immunotherapy[Title/Abstract] OR checkpoint[Title/Abstract] OR T-cell[Title/Abstract]) AND cancer[Title/Abstract])",
        "preferred_source": "pubmed",
    },
    "single_cell_splicing": {
        "label": "Single-Cell Splicing in Tumor Microenvironment",
        "arxiv_query": "(cat:q-bio.GN OR cat:q-bio.CB) AND (all:\"single-cell\" AND (all:splicing OR all:isoform) AND all:tumor)",
        "pubmed_query": "((single-cell[Title/Abstract] OR single cell[Title/Abstract]) AND (alternative splicing[Title/Abstract] OR isoform[Title/Abstract]) AND (tumor microenvironment[Title/Abstract] OR cancer[Title/Abstract]))",
        "preferred_source": "pubmed",
    },
    "rbp_splicing_cancer": {
        "label": "RNA-Binding Proteins & Splicing in Cancer",
        "arxiv_query": "(cat:q-bio.GN OR cat:q-bio.BM) AND (all:\"RNA-binding\" OR all:hnRNP OR all:\"SR protein\") AND all:splicing",
        "pubmed_query": "((RNA-binding protein[Title/Abstract] OR hnRNP[Title/Abstract] OR \"SR protein\"[Title/Abstract]) AND splicing[Title/Abstract] AND (cancer[Title/Abstract] OR tumor[Title/Abstract]))",
        "preferred_source": "pubmed",
    },
}


def list_topics() -> list[dict[str, str]]:
    return [
        {"key": key, "label": value["label"], "preferred_source": value.get("preferred_source", "arxiv")}
        for key, value in TOPIC_CATALOG.items()
    ]


def topic_query(topic: str, source: str) -> str:
    fallback = TOPIC_CATALOG["ai"]
    selected = TOPIC_CATALOG.get(topic, fallback)
    query_key = "pubmed_query" if source == "pubmed" else "arxiv_query"
    return selected.get(query_key, fallback[query_key])
