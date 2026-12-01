# Release Checklist

## Build
1. `scripts/build.ps1` (or `build.sh`) — frontend `npm install && npm run build`, `compileall backend`, `pytest`.
2. Confirm `frontend/dist/index.html` exists.

## Seed (first run / content update)
1. `python scripts/seed.py` — idempotent; safe to re-run.
2. Verify counts printed; second run adds 0.

## Smoke test
1. Start server: `scripts/run.ps1` (uvicorn on 127.0.0.1:8000).
2. `GET /health` -> `{"status":"ok"}`.
3. `GET /version` -> `{"version":"0.2.0","save_version":1}`.
4. Create a character, run one simulation tick, save/load.

## Versioning
- App version: `backend/core/version.py` (`APP_VERSION`).
- Save version: `SAVE_VERSION` (same file). Bump both when making breaking save changes; add a shim in `load_game`.

## Offline
- No model/server: MockRuntime is used automatically; full flow playable.