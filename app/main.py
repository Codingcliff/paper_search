from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.services.arxiv import published_within_last_week
from app.services.briefing import build_briefing, summarize_compare_view
from app.services.feed import fetch_recent_papers
from app.services.topics import list_topics
from app.services.trends import build_trend_report


class CompareRequest(BaseModel):
    papers: list[dict] = Field(default_factory=list)


app = FastAPI(title="PaperPulse", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
async def root() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/topics")
async def topics() -> dict:
    return {"topics": list_topics(), "sources": ["all", "arxiv", "pubmed"]}


@app.get("/api/papers")
async def papers(
    topic: str = Query(default="ai"),
    query: str = Query(default=""),
    source: str = Query(default="all"),
    days: int = Query(default=30, ge=1, le=120),
    limit: int = Query(default=40, ge=5, le=100),
) -> dict:
    try:
        items = fetch_recent_papers(topic=topic, query=query, source=source, limit=limit, days=days)
    except Exception as exc:  # noqa: BLE001 - return clean API error to UI
        raise HTTPException(status_code=502, detail=f"Failed to fetch papers: {exc}") from exc

    stats = {
        "count": len(items),
        "within_last_week": published_within_last_week(items),
        "avg_days_old": round(sum(item.get("days_old", 0) for item in items) / len(items), 1) if items else None,
    }
    return {"papers": items, "stats": stats}


@app.get("/api/trends")
async def trends(
    topic: str = Query(default="ai"),
    query: str = Query(default=""),
    source: str = Query(default="all"),
    days: int = Query(default=30, ge=1, le=120),
    limit: int = Query(default=80, ge=10, le=150),
) -> dict:
    try:
        items = fetch_recent_papers(topic=topic, query=query, source=source, limit=limit, days=days)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"Failed to fetch trends: {exc}") from exc
    return build_trend_report(items)


@app.get("/api/briefing")
async def briefing(
    topic: str = Query(default="ai"),
    query: str = Query(default=""),
    source: str = Query(default="all"),
    days: int = Query(default=30, ge=1, le=120),
    limit: int = Query(default=30, ge=5, le=80),
) -> dict:
    try:
        items = fetch_recent_papers(topic=topic, query=query, source=source, limit=limit, days=days)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"Failed to generate briefing: {exc}") from exc
    return build_briefing(items, topic=topic)


@app.post("/api/compare")
async def compare(payload: CompareRequest) -> dict:
    if len(payload.papers) < 2:
        raise HTTPException(status_code=400, detail="Select at least two papers to compare.")
    return summarize_compare_view(payload.papers[:6])
