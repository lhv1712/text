# Changelog

## [Unreleased]

### Added – Phase 15: Post-MVP Expansion & Hardening
- Content seed: `data/seed/*.json` + idempotent `scripts/seed.py`.
- Save versioning: `game_saves.save_version` (migration `i9j0k1l2m3n4`); legacy shim; reject future versions.
- Version: `backend/core/version.py` + `GET /version`.
- Performance: batched simulator commits; `accrue_economy(commit=False)`; 30-day <20s.
- Tests: `test_seed.py`, `test_save_version.py`; docs `RELEASE.md`, `CONTENT.md`.

### Added – Phase 14: Testing & MVP
- `pytest.ini` (testpaths, markers slow/ai).
- Tests: `test_save_load.py`, `test_mvp.py` (acceptance + 30-day sim),
  `test_offline.py` (MockRuntime full flow), `test_performance.py`
  (30-day <30s + 1920x1080 layout check).
- Build/run scripts: `scripts/build.ps1|sh`, `scripts/run.ps1|sh`.
- Docs: `docs/TESTING.md`, `docs/MVP_ACCEPTANCE.md`; README dev/prod/offline.

### Added – Phase 13: Frontend
- React 18 + Vite + TypeScript app under `frontend/` (replaces vanilla page).
- Panels: character, map, quest, faction, economy, military; AI Game Master chat (SSE),
  timeline, settings modal, player picker; fixed 1920x1080 grid with light/dark themes.
- API client + GameContext + useApi hook; Vite dev proxy `/api` → FastAPI.
- Backend glue: `GET /characters`, `GET /characters/{id}`, `POST /characters/{id}/load`,
  `GET /world/clock`, `GET /world/timeline`; FastAPI serves `frontend/dist` at `/`.
- Docs: `docs/FRONTEND_DESIGN.md`.

### Added – Phase 12: World Simulator
- Model: `populations`.
- Alembic migration `h8i9j0k1l2m3_add_world_simulator`.
- Engine `backend/systems/simulator.py`: deterministic day tick
  (`simulate_day`) running scheduler → NPC → faction/political → military →
  economic → population → consistency; bounded loops; last day in world_state.
- API `backend/api/simulation.py` (`/simulation` router) and schemas.
- Tests `tests/test_simulation.py`; extended `tests/test_database.py`.
- Docs: `docs/SIMULATION_DESIGN.md`.

### Added – Phase 11: Combat & Military
- Models: `locations.defense`; new `troop_types`, `armies`, `campaigns`, `battles`.
- Alembic migration `g7h8i9j0k1l2_add_combat_military`.
- Engine `backend/systems/military.py`: deterministic seeded personal combat with
  STR/equipment/skill/morale damage, troop types, armies + composition, army power,
  field battles with proportional casualties, sieges vs location defense with
  ownership transfer, and campaigns with battle log.
- API `backend/api/military.py` (`/military` router) and schemas.
- Tests `tests/test_military.py`; extended `tests/test_database.py`.
- Docs: `docs/MILITARY_DESIGN.md`.

### Added – Phase 10: Economy & Inventory
- Models: `items`, `properties`, `businesses`, `player_treasury`; `player_inventory.item_id`.
- Alembic migration `f6g7h8i9j0k1_add_economy`.
- Engine `backend/systems/economy.py`: item catalog, inventory add/remove, equip/unequip,
  consumables, deterministic market pricing, buy/sell with gold checks, property
  buy/sell, business buy/upgrade/sell, treasury deposit/withdraw, idempotent
  `accrue_economy` with tax.
- API `backend/api/economy.py` (`/economy` router) and schemas.
- Tests `tests/test_economy.py`; extended `tests/test_database.py`.
- Docs: `docs/ECONOMY_DESIGN.md`.

### Added – Phase 9: Faction & Politics
- Models: `factions.parent_id`; new `faction_relations` and `player_faction_reputation`.
- Alembic migration `e5f6g7h8i9j0_add_faction_politics`.
- Engine `backend/systems/faction.py`: factions + hierarchy (cycle-safe), leadership transfer,
  territory assign via `locations.owner_faction_id`, canonical inter-faction relations,
  deterministic diplomacy (war/peace/alliance/break), bounded per-player reputation,
  one-faction leader-locked recruitment, political events logged to `world_events`.
- API `backend/api/factions.py` (`/factions` router) and schemas.
- Tests `tests/test_factions.py`; extended `tests/test_database.py`.
- Docs: `docs/FACTION_DESIGN.md`.

### Added – Phase 8: Quest Engine
- Models: extended `quests` (objectives, prerequisites, rewards, failure_conditions,
  branches, time_window) and `quest_objectives` (objective_type, target_id,
  required_count, current_count, objective_group).
- Alembic migration `d4e5f6g7h8i9_add_quest_engine`.
- Engine `backend/quests/engine.py`: definitions + validation/dedup, prerequisites,
  time windows, instances, typed objective progress, rewards (code-applied, idempotent),
  failure evaluation, branching flags, availability.
- AI `backend/ai/quests.py` + prompts: draft generation with code validation/dedup and
  offline fallback.
- API `backend/api/quests.py` (`/quests` router) and schemas.
- Tests `tests/test_quests.py`; extended `tests/test_database.py`.
- Docs: `docs/QUEST_DESIGN.md`.

### Added – Phase 7: NPC & Memory System
- Models: `npc_profiles`, `npc_goals`, `npc_schedules`; extended `npc_memory`
  (`memory_type`, `location_id`, `participant_ids`, `decay_at_day`, `promoted`).
- Alembic migration `c3d4e5f6g7h8_add_npc_system`.
- Engine `backend/engine/npc.py`: profiles, goals, schedules, memory lifecycle
  (record/promote/decay/retrieve), perception (location co-presence), attitude,
  deterministic autonomous action.
- AI `backend/ai/dialogue.py` + prompts: validated JSON dialogue with fallback.
- API `backend/api/npc.py` (`/npc` router) and schemas.
- Tests `tests/test_npc.py`; extended `tests/test_database.py`.
- Docs: `docs/NPC_DESIGN.md`, `TASKS.md`.