# Tests

Run all tests from the repository root (no network access needed):

```bash
python -m unittest discover tests
```

- `test_ademe.py`: ADEME collector and its filters.
- `test_bpifrance.py`: Bpifrance scraper (parsing of the listing and call pages, paging, robots.txt).
- `test_export_csv.py`: common CSV export (columns, all sources, `date_ajout`).
