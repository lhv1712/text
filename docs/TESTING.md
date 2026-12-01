# Testing

## Run
```powershell
pytest            # all tests (pytest.ini: testpaths=tests, -q)
pytest -m "not slow"   # skip long tests
pytest tests/test_mvp.py -k 30_day
```

## Layout
- `tests/test_character.py` – character creation/attributes/skills.
- `tests/test_world.py` – travel, discovery, map.
- `tests/test_ai.py` – MockRuntime AI JSON/stream.
- `tests/test_database.py` – schema, FK, quest/economy/military columns.
- `tests/test_npc.py` – NPC profile, memory, perception, dialogue.
- `tests/test_quests.py` – quest definitions, prereqs, progress, rewards, failure, branching.
- `tests/test_factions.py` – factions, hierarchy, relations, reputation, recruitment.
- `tests/test_economy.py` – items, inventory, trade, market, property, business, treasury, accrual.
- `tests/test_military.py` – troop types, armies, combat, battles, sieges, campaigns.
- `tests/test_simulation.py` – day tick, scheduler, population, NPC move, military, consistency.
- `tests/test_save_load.py` – save/load snapshot.
- `tests/test_mvp.py` – MVP acceptance flows + 30-day simulation.
- `tests/test_offline.py` – full flow on MockRuntime (offline).
- `tests/test_performance.py` – 30-day sim time bound + 1920x1080 layout static check.

## Markers
- `slow` – long-running (30-day sim, performance).
- `ai` – AI runtime tests (MockRuntime by default).

## Offline / AI
- Default AI tests use `MockRuntime` (no model/server/network).
- Real-model benchmark: `python tests/benchmark_ai.py` (skipped if model/server missing).

## Performance
- 30-day seeded simulation must finish under 30s.
- Full suite under 120s (generous, avoids flakiness).

## Build
- `scripts/build.ps1` / `scripts/build.sh`: frontend `npm install && npm run build`, `compileall backend`, `pytest`.
- `scripts/run.ps1` / `scripts/run.sh`: `uvicorn backend.main:app` serving `frontend/dist` at `/`.