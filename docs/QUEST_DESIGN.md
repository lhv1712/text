# Quest Engine Design (Phase 8)

## Overview
Fixed and dynamic quests with typed objectives, prerequisites, time windows, rewards, failure conditions, and branching. Game Engine is source of truth; AI only drafts quests, code validates.

## Data model
### quests (definition)
- `name`, `description`, `quest_type`, `is_active`
- `objectives` (JSON template list): `{objective_text, objective_type, target_id, required_count, objective_group, objective_order}`
- `prerequisites` (JSON list): `{type, key?, value?}`
- `rewards` (JSON list): `{type, ...}`
- `failure_conditions` (JSON list of strings)
- `branches` (JSON list): `{objective_order, set_flags, next_quest_id}`
- `time_window` (JSON): `{available_from, available_to, deadline_day}`

### quest_instances
- `quest_id`, `player_id`, `status` (active/completed/failed/abandoned), `world_day_started`, `world_day_completed`

### quest_objectives
- `quest_instance_id`, `objective_text`, `objective_order`
- `objective_type` (reach_location/talk/kill/collect/survive/flag)
- `target_id`, `required_count`, `current_count`, `objective_group`

## Objective types
- reach_location: target_id -> Location
- talk / kill: target_id -> Character
- collect: item name (target_id nullable)
- survive / flag: no target required

## Completion semantics
- Standalone objectives (objective_group null): all must be complete.
- Grouped objectives: alternatives; a group is satisfied when ≥1 member complete.
- Instance completes when all standalone complete AND every group has ≥1 complete.
- Rewards applied exactly once, only via `complete_quest` (status active -> completed).

## Prerequisites (code-evaluated)
- quest_completed (key=quest_id), level_min (value), attribute_min (key=attr,value),
  faction_member (key=faction_id), item (key=name,value=count), world_day_min (value),
  flag (key=flag_name -> world_state `flag:<key>`).

## Time window
- available_from / available_to (world_day) gate acceptance.
- deadline_day (with failure_conditions `deadline_day`) fails the instance when passed.

## Rewards (code-applied, idempotent)
- gold -> player_profiles.gold
- experience -> character.add_experience
- item -> player_inventory upsert by name
- reputation -> character.reputation
- relationship -> npc.adjust_attitude(npc_id, player, delta)
- unlock_quest -> world_state `unlock:<quest_id>`

## Failure conditions
- deadline_day, player_dead, target_dead, abandon. `evaluate_failure` auto-fails active instances.

## Branching
- On objective completion, `set_flags` written to world_state (`flag:<key>`), and
  `next_quest_id` recorded as `unlock:<id>` so prerequisite `flag`/`unlock` can gate it.

## Generator
- `generate_quest_draft`: AI JSON -> `validate_definition` + dedup (name; type+objective set).
- Invalid/duplicate -> fallback template quest. AI never persists.

## API (`/quests`)
- POST /quests, GET /quests, GET /quests/available?player_id=
- POST /quests/{id}/accept
- GET /quests/instances?player_id=&status=, GET /quests/instances/{iid}
- POST /quests/instances/{iid}/objectives/{oid}/progress
- POST /quests/instances/{iid}/complete | /fail | /abandon
- POST /quests/generate

## Constants
`backend/quests/engine.py`: VALID_OBJECTIVE_TYPES, VALID_PREREQ_TYPES, VALID_REWARD_TYPES,
VALID_FAILURE_TYPES, DEFAULT_OBJECTIVE_TYPE.