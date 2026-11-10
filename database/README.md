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
