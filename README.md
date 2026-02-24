# PaperPulse

PaperPulse is a local research reading cockpit for quickly catching up on new AI and biomedical papers from arXiv and PubMed.

## What it does

- Pulls recent papers by topic (`AI`, `CV`, `LLM`, `Alternative Splicing in Cancer`, and more).
- Supports `arXiv`, `PubMed`, or blended (`all`) source mode.
- Shows trend momentum from abstracts.
- Generates quick briefing cards (must-reads, themes, blind spots).
- Compares selected papers side-by-side.
- Saves a local reading queue in your browser.

## Prerequisites

- Python `3.10+`
- Internet access to:
  - `export.arxiv.org`
  - `eutils.ncbi.nlm.nih.gov`

## Install

```bash
git clone <your-repo-url>
cd my_proj
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run

```bash
source .venv/bin/activate
uvicorn app.main:app --reload
```

Open: `http://127.0.0.1:8000`

## First-use flow

1. Pick a topic.
2. Pick source (`All`, `arXiv`, `PubMed`).
3. Set time window and paper limit.
4. Click `Load Papers`.
5. Use:
   - `Refresh Trends` for trend radar
   - `Generate Briefing` for fast digest
   - Compare checkboxes + `Run Compare` for side-by-side analysis

## Splicing and oncology topics included

- Alternative Splicing in Cancer
- Spliceosome Mutations (SF3B1/U2AF1/SRSF2)
- Splicing Therapeutics in Oncology
- Splicing-Derived Neoantigens and Immunotherapy
- Single-Cell Splicing in Tumor Microenvironment
- RNA-Binding Proteins and Splicing in Cancer

## API endpoints

- `GET /api/topics`
- `GET /api/papers?topic=cv&source=all&query=object+detection&days=30&limit=40`
- `GET /api/trends?topic=cv&source=all&query=object+detection&days=30&limit=80`
- `GET /api/briefing?topic=cv&source=all&query=object+detection&days=30&limit=30`
- `POST /api/compare`

## Notes

- This app uses public APIs and does not require API keys by default.
- Briefing and trend outputs are heuristic and meant for fast triage, not final scientific judgment.
