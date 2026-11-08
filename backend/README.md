# Backend (FastAPI) et scrapers

Responsables : Hok-Meng, Oussama.

- `main.py` : squelette de l'API (endpoint `/health` pour vérifier qu'elle tourne).
- `scrapers/` : un fichier par source (`bpifrance.py`, `ademe.py`, ...).

Avant de scraper, vérifier si la source propose une API ou de l'open data
(data.gouv.fr, Aides-territoires). Respecter les conditions d'utilisation des sites.

Lancer l'API (après avoir décommenté fastapi et uvicorn dans requirements.txt) :

```bash
uvicorn backend.main:app --reload
```
