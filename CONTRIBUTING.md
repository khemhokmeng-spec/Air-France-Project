# Working together on the repository

## Simple rules

1. **Never work directly on `main`.** `main` must always work.
2. **One branch per task**, named `module/description`, for example
   `backend/scraper-bpifrance` or `frontend/alerts-page`.
3. **Use a Pull Request (PR) to merge** into `main`, reviewed by at least
   one other team member.
4. **Small commits with a clear message**: "Add Bpifrance scraper"
   rather than "update".
5. **No secrets in the repository** (API keys, passwords). Use `.env`.
6. **No confidential Air France documents** in a public repository.

## Workflow

```bash
git checkout main
git pull                              # get the latest version
git checkout -b backend/scraper-ademe # create your branch

# ... write code ...

git add .
git commit -m "Add ADEME scraper"
git push -u origin backend/scraper-ademe
```

Then, on GitHub: click **Compare & pull request**, describe the change,
request a review, and merge.

## In case of a conflict

Two people changed the same file: Git reports it when merging. Talk to each
other, keep both useful changes, then commit.
To limit conflicts, everyone stays in the folder of their own module.
