# Database

Owners: Rakesh, Haoyu.

This folder contains the PostgreSQL foundation using SQLAlchemy. It is not
connected to the API or Streamlit yet, so the app still shows the sample offers.

## What is in this folder?

- `models.py` defines application tables, collector records, project documents and analysis history.
- `connection.py` reads the connection URL from `.env` and handles database sessions.
- `queries.py` has a few queries to get offers, find a user's projects and save an application.
- `migrations/` keeps track of table changes with Alembic.

## PostgreSQL tables

| Table | Main fields | Relationships |
|---|---|---|
| `users` | unique email, name | owns projects and saved applications |
| `projects` | name, description, location, optional budget, currency | belongs to a user |
| `funding_opportunities` | title, funder, aid type, deadline, summary, eligibility, required documents, keywords, unique source URL, raw text | has criteria |
| `criteria` | category, description, mandatory flag | belongs to an opportunity |
| `saved_applications` | status, notes | references a user, project and opportunity |

Each table has an integer ID. Users, projects, offers and saved applications
also have a creation date. A project budget cannot be negative, and an application
can be `saved`, `draft`, `submitted` or `archived`. Saving the same offer for the
same user and project twice does not create a second application.

Deleting an offer through the ORM also deletes its criteria. If a saved
application still refers to that offer, the database blocks the deletion. The
same protection applies to users and projects linked to saved applications.

For now, this only covers the basic records. Login, organizations and funding rounds can be added later. When connecting the API, we
still need to normalize email addresses and check user permissions.
`save_application()` checks that the project belongs to the user; writing directly
to the models skips that check.

The PostgreSQL schema uses the source URL to avoid duplicate offers for now. The collector should
clean up URLs before saving them.

## PostgreSQL setup

From the repository root, activate your virtual environment, then run:

```bash
pip install -r requirements.txt
cp .env.example .env
```

You will need PostgreSQL running locally. If you use Docker, start it with:

```bash
docker run --name fundingfinder-postgres \
  -e POSTGRES_USER=fundingfinder \
  -e POSTGRES_PASSWORD=change_me \
  -e POSTGRES_DB=fundingfinder \
  -p 127.0.0.1:5432:5432 \
  -v fundingfinder-postgres-data:/var/lib/postgresql/data \
  -d postgres:16
```

The example above uses a local test password. If you change it, update `.env` too:

```dotenv
DATABASE_URL=postgresql+psycopg://fundingfinder:change_me@localhost:5432/fundingfinder
```

Once PostgreSQL is ready, create the tables:

```bash
alembic upgrade head
alembic current
```

Next time, you can restart the same container with
`docker start fundingfinder-postgres`. The migration creates empty tables; it
does not add sample users or offers.

## Using it in Python

```python
from database.connection import session_scope
from database.models import User, Project
from database.queries import list_opportunities

with session_scope() as session:
    user = User(email="demo@example.com", name="Demo")
    session.add(user)
    session.flush()  # assigns user.id before creating the project
    session.add(Project(user_id=user.id, name="Demo project",
                        description="Industrial energy efficiency"))

with session_scope() as session:
    for offer in list_opportunities(session, funder="ADEME"):
        print(offer.id, offer.title)
```

`session_scope()` saves the changes when the block finishes. If something fails,
it rolls them back and closes the session. Read the results or turn them into
response data inside the `with` block. The query functions leave committing to
this block.

Calling `save_application()` again returns the existing application. If two
requests try to save it at exactly the same time, the database may raise an
`IntegrityError`; the API will need to handle that case.

`list_opportunities()` can filter by funder and hide expired offers. It also
accepts `limit` and `offset` for pagination. Offers without a deadline stay in the
list, but we still need to check whether they are actually open. Pass `today`
explicitly if the API needs to use a particular timezone for date filtering.

## Connecting the current frontend

The frontend uses French field names. Here are the matching database names:

| Prototype | ORM field |
|---|---|
| `titre` | `title` |
| `financeur` | `funder` |
| `type_aide` | `aid_type` |
| `date_limite` | `deadline` |
| `date_ajout` | `created_at` |
| `resume` | `summary` |
| `eligibilite` | `eligibility` |
| `pieces_requises` | `required_documents` |
| `mots_cles` | `keywords` (comma-separated text for prototype compatibility) |
| `lien` | `source_url` |

## Changing the tables

After editing `models.py`, generate a migration and check it before applying it:

```bash
alembic revision --autogenerate -m "Describe the schema change"
# Review the generated migration before applying it.
alembic upgrade head
alembic check
```

The database must be running and up to date before generating a new migration.
Use Alembic to create and change tables so everyone can apply the same changes.

`alembic downgrade -1` undoes the last migration. Undoing the first one deletes
the five application tables and their data. To just look at the SQL without connecting to
PostgreSQL, run `alembic upgrade head --sql`.

## Running the checks

```bash
python -m unittest discover -s tests -p 'test_database.py' -v
```

Integration tests use temporary PostgreSQL databases. Set `TEST_DATABASE_URL`
to a PostgreSQL account with CREATEDB permission before running them; see
[tests/README.md](../tests/README.md). Without it, integration tests are skipped.

We still need to agree on source-specific identifiers for detecting updates,
and on fields such as amount, topic and publication date.

## Collector storage and CSV export

The `offers` table stores normalized records from the four collectors in PostgreSQL.
It keeps the French field names, JSON lists, and the source/title/funder/link unique
key used by the CSV export. It is separate from the five application tables;
transfer into `funding_opportunities` is not implemented yet.

After `alembic upgrade head`, run any of these from the repository root:

```bash
python -m database.sync_ademe
python -m database.sync_bpifrance
python -m database.sync_ile_de_france
python -m database.sync_aides_territoires
python -m backend.export_csv
```

All commands use `DATABASE_URL`. Aides-territoires also requires
`AIDES_TERRITOIRES_API_KEY`. CSV export preserves existing `date_ajout` values.
The daily workflow uses a fresh PostgreSQL service and applies migrations before
collecting offers. Existing local database files are not imported or deleted.

Daily update: the GitHub Actions workflow `.github/workflows/daily-update.yml` runs every day at 05:23 UTC (GitHub may start it later when its servers are busy). It runs the tests, then the ADEME, Bpifrance, Île-de-France and Aides-territoires syncs on an empty database, then the export, and commits `data/funding_offers.csv` to `main` when it changed. If a source fails, nothing is committed and the previous file stays. It can also be started by hand from the Actions tab ("Daily offers update" → "Run workflow"). The Aides-territoires sync needs a repository secret named `AIDES_TERRITOIRES_API_KEY` (Settings → Secrets and variables → Actions); without it the run fails and the CSV is left as it is. To add another funder, add its sync command to the workflow.


## Frontend persistence (migration 0003)

The current `frontend/app1.py` has an offer watch and a project upload/analysis
screen. The schema now also covers the data needed to reopen an analysis:

| Frontend data | Storage |
|---|---|
| Uploaded PDF/PPTX/DOCX/XLSX/TXT | `project_documents`: project, original filename, MIME type, file bytes, extracted text, creation time |
| One completed analysis | `project_analyses`: document, method/version, creation time |
| Ranked funding cards | `analysis_results`: position, title, funder, link, deadline, matched and missing keyword lists |
| First discovery of a collected offer | `offers.date_ajout`, set on insertion and preserved by upsert |

Each upload creates a new document record; analyses refer to that document.
The project supplies ownership, so it is not duplicated in analysis tables.
Files are stored as binary data for this prototype; large-file object storage can
be added later. Treat saved documents as immutable to retain analysis inputs.
Results snapshot the displayed offer fields, so a later source update does not
change old results. They can represent sample offers or collector records without
requiring transfer to `funding_opportunities` first.

Use `save_project_document()`, `save_project_analysis()` and
`load_analysis_results()` inside `session_scope()`. These helpers check project
ownership. Analysis saving accepts the dictionaries returned by
`analyser_projet()`; reading reconstructs the `afficher_resultats()` format.
Counts, ratios and strength labels are calculated from the stored keyword lists.
Filters, deadline countdowns and downloadable checklist ZIPs are generated when
needed rather than stored separately.

`load_offers(include_date_added=True)` includes the database discovery date as a
Python date. Its default output and the existing CSV export remain compatible.
The CSV still preserves its own historical first-seen dates across fresh daily
databases. Existing database rows receive the migration day as `date_ajout`;
that is a backfill, not their historical discovery date.

Apply with `alembic upgrade head`. Downgrading 0003 removes document and analysis
history and the new discovery-date column. The Streamlit demo still uses sample
data; API/frontend wiring and user authentication are separate work.
