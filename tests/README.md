# Tests

Install the requirements, then run `python -m unittest discover -s tests -v`.
Collector parsing tests mock network requests.

Database and CSV integration tests require PostgreSQL and `TEST_DATABASE_URL`,
for example `postgresql+psycopg://fundingfinder:change_me@localhost:5432/fundingfinder`.
The test account must have CREATEDB permission. Each integration test creates a
uniquely named database, applies migrations, and drops only that database afterward.
Without this variable, integration tests are reported as skipped.
