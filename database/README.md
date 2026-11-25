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

Run `python -m database.sync_ademe` to fetch the open ADEME offers and upsert them into SQLite. No API key is needed.

Run `python -m database.sync_bpifrance` to fetch the open Bpifrance calls for projects and upsert them into SQLite. It needs `beautifulsoup4` and takes about 30 seconds, because it reads the listing and then each call page with a one-second pause.

## CSV export

Run `python -m backend.export_csv` after the syncs. It reads every offer in SQLite, whatever its source, and writes one file, `data/funding_offers.csv`. Columns: the fields of the common format (`titre, financeur, type_aide, date_limite, resume, eligibilite, pieces_requises, mots_cles, lien, source, date_maj`), then `date_ajout`. The two list fields are written as text separated by ", ".

`date_ajout` is the day an offer first appeared in the CSV. SQLite does not store it: the export reads it back from the previous CSV, so an offer already in the file keeps its date and a new one gets today's date. An offer whose title, funder or link changes at the source counts as a new offer.

The storage never deletes an offer, so a local database that has been used for several days also holds offers that are no longer published. For a clean export, delete `data/funding.db` and run the syncs again before exporting.

Daily update: the GitHub Actions workflow `.github/workflows/daily-update.yml` runs every day at 05:23 UTC (GitHub may start it later when its servers are busy). It runs the tests, then the ADEME, Bpifrance, Île-de-France and Aides-territoires syncs on an empty database, then the export, and commits `data/funding_offers.csv` to `main` when it changed. If a source fails, nothing is committed and the previous file stays. It can also be started by hand from the Actions tab ("Daily offers update" → "Run workflow"). The Aides-territoires sync needs a repository secret named `AIDES_TERRITOIRES_API_KEY` (Settings → Secrets and variables → Actions); without it the run fails and the CSV is left as it is. To add another funder, add its sync command to the workflow.

Notes on the ADEME offers:

- They include programs run by ADEME and programs run with ADEME by another operator (Bpifrance, CCI, some Regions); `financeur` lists every operator, the contact operator first.
- `type_aide` is `Subvention`, `Prêt`, `Étude` (a study or diagnostic, usually subsidised) or `Formation`.
- `pieces_requises` is empty because the source does not list the documents to provide. `date_maj` is empty because the source gives no per-offer update date.
- An empty `date_limite` means the source gives no end date.

Notes on the Bpifrance offers:

- They are the calls listed on Bpifrance's "Appels à projets et concours" page, which only shows open calls. Bpifrance's permanent products (loans, guarantees) are not included.
- `type_aide` is the category shown by Bpifrance (`Appel à projets` or `Concours`); the pages do not say in a structured way whether the aid is a grant or a loan.
- `eligibilite` is the page section about who can apply (for example "Critères d'éligibilité" or "Porteurs de projet"). It is empty when the page has no such section, which is common: the pages are free text.
- `pieces_requises` holds the titles of the documents offered for download on the page (application file, specifications). `mots_cles` are Bpifrance's own labels.
- This is HTML scraping: if Bpifrance redesigns its pages, the collector must be updated. It follows `robots.txt` and identifies itself in its User-Agent.

## Sources and attribution

- Bpifrance: https://www.bpifrance.fr/nos-appels-a-projets-concours — public pages of the calls for projects; each offer links to its page.

- ADEME offers: “Transition écologique des entreprises” (Mission Transition Écologique, a public service of the French State and ADEME), https://mission-transition-ecologique.beta.gouv.fr/aides-entreprise — public JSON feed `/api/programs`, read once per run. The feed is not officially documented, so the collector may need an update if it changes. ADEME's own site (agirpourlatransition.ademe.fr) blocks automated requests and is not scraped; offers link to it.

- Aides-territoires: https://aides-territoires.beta.gouv.fr/ — cite the source and its latest data update.
- Région Île-de-France, “Aides et appels à projets de la Région”: https://data.iledefrance.fr/explore/dataset/aides-appels-a-projets/ — Licence Ouverte Etalab v2.0. Cite the source and show the latest dataset update date displayed on the portal.

The `date_maj` field is the date associated with an individual offer; it is not the dataset-wide update date. Offers without a published closing date should be checked on the source page before applying.
