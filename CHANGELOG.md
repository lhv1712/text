# Changelog

## [Unreleased]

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