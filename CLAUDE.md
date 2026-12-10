# grad-applications: working on this repo

- `shared/grad.py` and `shared/drive.md` are the single source. Never edit the copies in
  `skills/*/scripts/grad.py` or `skills/*/references/drive.md`; edit `shared/`, then run
  `python tools/sync_shared.py`.
- Run `python -m pytest -q` after any change to the CLI. Tests pin today's date to 2026-12-10.
- Every grad.py command prints one JSON object; exit 0 ok, 1 problems found, 2 bad input. Keep it so.
- Examples use fictional schools and example.org links. Never put real deadlines or fees in the repo:
  they go stale. Real facts are researched per user, with sources.
- Writing style for docs and skills: plain, short sentences; no em dashes.
