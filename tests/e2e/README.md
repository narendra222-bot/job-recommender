# End-to-end checks (need the real data and running servers)

These are not part of `pytest` / CI because they need the built data (`data/`), the
backend on :8000 and the frontend on :5173 (see the main README). Run from the repo root:

```bash
uv run python -I tests/e2e/api_smoke.py                                  # every API endpoint, ~60 checks
uv run --with websocket-client python tests/e2e/full_audit.py            # click-through in headless Chromium, ~80 checks
uv run --with websocket-client python tests/e2e/quick_flow.py            # short log-in -> pages -> log-out flow
uv run python -I tests/e2e/clean_test_data.py                            # remove the test accounts and uploads they create
```

Screenshots go to `tests/e2e/shots/` (not committed).
