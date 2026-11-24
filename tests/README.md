# Tests

After installing the requirements, run this from the repository root:

```bash
python -m unittest discover -s tests -p 'test_database.py' -v
```

The test uses a temporary SQLite database to try the migrations and basic
queries. It leaves your own database alone. We still need to test with a running
PostgreSQL server.
