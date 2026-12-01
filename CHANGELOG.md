# Changelog

## [Unreleased]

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