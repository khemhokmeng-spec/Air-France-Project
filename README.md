# FundingFinder — Automating the search for funding

PI2 project (team P53_T3, ESILV) for Air France.

A tool that gathers external funding opportunities (Bpifrance, ADEME, Île-de-France Region, France 2030) in one place and helps identify the ones that match Air France's projects.

## Run the current prototype

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run frontend/app1.py
```

`frontend/app1.py` is the latest version (funding watch + project analysis).
`frontend/app.py` is the first version, kept for reference.
The data shown is fictional for now.

## Repository layout

| Folder | Content | Owners |
|---|---|---|
| `frontend/` | Streamlit interface (offer list, filters, details, project analysis) | Manon, Russell |
| `backend/` | FastAPI API and collection scrapers (`backend/scrapers/`) | Hok-Meng, Oussama |
| `database/` | Schema, SQLAlchemy models, migrations | Rakesh, Haoyu |
| `ai/` | Matching and scoring, automatic summaries, prompts | Rakesh, Haoyu |
| `docs/` | Documentation, team organization | Everyone |
| `tests/` | Tests | Everyone |

Split taken from `docs/Organization.docx`. It may change.

## Next steps

1. Define the fields of a funding offer (see `database/README.md`).
2. Replace the fictional frontend data with the database.
3. Write a first scraper (one source) and connect it to the database.
4. Replace the keyword-based analysis with real scoring.

See `CONTRIBUTING.md` for how to work together.
