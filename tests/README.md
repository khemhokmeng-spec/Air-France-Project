# Tests

Run all tests from the repository root (no network access needed):

```bash
python -m unittest discover tests
```

- `test_ademe.py`: ADEME collector, its filters, and the CSV export.
- `test_bpifrance.py`: Bpifrance scraper (parsing of the listing and call pages, paging, robots.txt).
