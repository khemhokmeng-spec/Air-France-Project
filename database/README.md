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

## Sources and attribution

- Aides-territoires: https://aides-territoires.beta.gouv.fr/ — cite the source and its latest data update.
- Région Île-de-France, “Aides et appels à projets de la Région”: https://data.iledefrance.fr/explore/dataset/aides-appels-a-projets/ — Licence Ouverte Etalab v2.0. Cite the source and show the latest dataset update date displayed on the portal.

The `date_maj` field is the date associated with an individual offer; it is not the dataset-wide update date. Offers without a published closing date should be checked on the source page before applying.
