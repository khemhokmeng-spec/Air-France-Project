# FundingFinder — Automatisation de la recherche de financements

Projet PI2 (équipe P53_T3, ESILV) pour Air France.
Outil qui centralise les opportunités de financement externe (Bpifrance, ADEME,
Région Île-de-France, France 2030) et aide à repérer celles qui correspondent
aux projets d'Air France.

## Lancer le prototype actuel

```bash
python -m venv .venv
source .venv/bin/activate        # Windows : .venv\Scripts\activate
pip install -r requirements.txt
streamlit run frontend/app1.py
```

`frontend/app1.py` est la version la plus récente (veille + analyse de projet).
`frontend/app.py` est la première version, gardée pour référence.
Les données affichées sont pour l'instant fictives.

## Organisation du dépôt

| Dossier | Contenu | Responsables |
|---|---|---|
| `frontend/` | Interface Streamlit (liste d'offres, filtres, détails, analyse de projet) | Manon, Russell |
| `backend/` | API FastAPI et scrapers de collecte (`backend/scrapers/`) | Hok-Meng, Oussama |
| `database/` | Schéma, modèles SQLAlchemy, migrations | Rakesh, Haoyu |
| `ai/` | Matching et scoring, résumés automatiques, prompts | Rakesh, Haoyu |
| `docs/` | Documentation, organisation de l'équipe | Tous |
| `tests/` | Tests | Tous |

Répartition issue de `docs/Organization.docx`. Elle peut évoluer.

## Prochaines étapes

1. Définir les champs d'une offre (voir `database/README.md`).
2. Remplacer les données fictives du frontend par la base de données.
3. Écrire un premier scraper (une source) et le brancher sur la base.
4. Remplacer l'analyse par mots-clés par un vrai scoring.

Voir `CONTRIBUTING.md` pour la façon de travailler à plusieurs.
