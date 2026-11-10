# Backend (FastAPI) and scrapers

Owners: Hok-Meng, Oussama.

- `main.py`: API skeleton (`/health` endpoint to check that it runs).
- `scrapers/`: one file per source (`bpifrance.py`, `ademe.py`, ...).

Before scraping, check whether the source offers an API or open data
(data.gouv.fr, Aides-territoires). Respect each website's terms of use.

Run the API (after uncommenting fastapi and uvicorn in requirements.txt):

```bash
uvicorn backend.main:app --reload
```
