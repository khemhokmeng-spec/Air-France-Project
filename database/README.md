# Database

Owners: Rakesh, Haoyu.

Prototype: SQLite. Target: PostgreSQL (see `docs/Organization.docx`).

## Fields of an offer (starting proposal, to be validated by the team)

Fields used by the current prototype (names as in the code):
`titre` (title), `financeur` (funder), `type_aide` (type of aid),
`date_limite` (deadline), `resume` (summary), `eligibilite` (eligibility),
`pieces_requises` (required documents), `mots_cles` (keywords), `lien` (link).

To discuss: amount, topic, publication date, source, and a unique identifier
to detect duplicates and updates.

## SQLite storage

Use `database.storage.save_offers(offers)` to insert or update normalized offer dictionaries. The local file is `data/funding.db` and is ignored by Git. `load_offers()` returns offers ordered by deadline, with undated offers last. Lists are stored as JSON.

Duplicate identity uses `source`, `titre`, `financeur`, and `lien`; repeated records update their details. This is a prototype key until source-specific identifiers are agreed.

Run `python -m database.sync_aides_territoires` from the repository root to fetch all eligible Aides-territoires offers and upsert them into SQLite.

Run `python -m database.sync_ile_de_france` to fetch Île-de-France offers and upsert them into SQLite.

Run `python -m database.sync_ademe` to fetch the open ADEME offers and upsert them into SQLite. No API key is needed. The same run also writes `data/ademe_offers.csv` with the columns agreed with the frontend team (`titre, financeur, type_aide, date_limite, date_ajout, resume, eligibilite, pieces_requises, mots_cles, lien`). `date_ajout` is the day an offer was first collected and is kept from one run to the next, so new offers can be spotted.

Daily update: the GitHub Actions workflow `.github/workflows/daily-update.yml` runs the tests and this sync every day at 05:00 UTC, then commits `data/ademe_offers.csv` to `main` when it changed. It can also be started by hand from the Actions tab ("Daily offers update" → "Run workflow"). Only the CSV is updated on GitHub; the SQLite file stays local. To add another funder to the daily update, add its sync command and its CSV to the workflow.

Notes on the ADEME offers:

- They include programs run by ADEME and programs run with ADEME by another operator (Bpifrance, CCI, some Regions); `financeur` lists every operator, the contact operator first.
- `type_aide` is `Subvention`, `Prêt`, `Étude` (a study or diagnostic, usually subsidised) or `Formation`.
- `pieces_requises` is empty because the source does not list the documents to provide. `date_maj` is empty because the source gives no per-offer update date.
- An empty `date_limite` means the source gives no end date.

## Sources and attribution

- ADEME offers: “Transition écologique des entreprises” (Mission Transition Écologique, a public service of the French State and ADEME), https://mission-transition-ecologique.beta.gouv.fr/aides-entreprise — public JSON feed `/api/programs`, read once per run. The feed is not officially documented, so the collector may need an update if it changes. ADEME's own site (agirpourlatransition.ademe.fr) blocks automated requests and is not scraped; offers link to it.

- Aides-territoires: https://aides-territoires.beta.gouv.fr/ — cite the source and its latest data update.
- Région Île-de-France, “Aides et appels à projets de la Région”: https://data.iledefrance.fr/explore/dataset/aides-appels-a-projets/ — Licence Ouverte Etalab v2.0. Cite the source and show the latest dataset update date displayed on the portal.

The `date_maj` field is the date associated with an individual offer; it is not the dataset-wide update date. Offers without a published closing date should be checked on the source page before applying.
