# NPC & Memory System Design (Phase 7)

## Overview
NPCs have personality, personal goals, daily schedules, relationships, and short/long-term memory. The Game Engine is the source of truth; the local AI only produces dialogue, which code validates.

## Data model
### npc_profiles
- `npc_id` (FK characters.id, unique)
- `personality` (JSON: trait -> score, e.g. `{"brave": 8, "greedy": 3}`)
- `summary` (short text)
- `current_goal_id` (FK npc_goals.id, nullable)

### npc_goals
- `npc_id` (FK characters.id, indexed)
- `goal_text`, `goal_type` (survival/social/wealth/power/...), `priority`
- `status` (active/done/abandoned), `world_day_created`

### npc_schedules
- `npc_id` (FK characters.id, indexed)
- `location_id` (FK locations.id)
- `start_hour`, `end_hour` (0..23, supports wrap-around)
- `activity`, `day_of_week` (nullable = daily)

### npc_memory (extended)
- `memory_type` (`short` | `long`)
- `importance` (1..10)
- `location_id`, `participant_ids` (JSON), `source_event_id`
- `decay_at_day`, `promoted`

## Memory lifecycle
1. `record_memory` -> `memory_type='short'`, `decay_at_day = world_day + DEFAULT_SHORT_TTL_DAYS`.
2. `promote_memory` (importance >= PROMOTE_IMPORTANCE or repeated) -> `memory_type='long'`, `promoted=1`, no decay.
3. `decay_memories` prunes expired, non-promoted short-term memories.
4. `retrieve_memories` prunes first, then ranks by importance desc, recency, id.

## Perception (location co-presence)
An NPC perceives an event only when:
- it is in the same location as the event (`npc.location_id == event.location_id`), or
- it is listed in the event `participant_ids`.

`record_witnessed_event` writes a memory only when perceived, so retrieval can never surface unperceived facts.

## Dialogue contract
Input: npc_id, player_id, message.
AI JSON: `{ "reply": str, "reveals": [memory_id...], "attitude_delta": int }`.
Validation:
- `reply` must be a non-empty string, else fallback template.
- `reveals` filtered to retrieved memory ids only (unknown ids dropped).
- `attitude_delta` clamped to [-50, 50], attitude clamped to [-100, 100].
Side effects: attitude applied via engine; interaction memory recorded when co-present.
Fallback: template reply by attitude band when model missing or JSON invalid (offline-safe).

## Autonomous action (P7-12)
`decide_npc_action(db, npc_id, day, hour)` (deterministic):
1. If a schedule matches the hour -> `follow_schedule`.
2. Else if an active current goal exists -> `pursue_goal`.
3. Else `idle`.

## API surface (`/npc`)
- `POST/GET /npc/{npc_id}/profile`
- `POST /npc/{npc_id}/goals`, `POST /npc/{npc_id}/goals/{goal_id}/complete`
- `POST /npc/{npc_id}/schedule`, `GET /npc/{npc_id}/schedule?hour=&day_of_week=`
- `GET /npc/{npc_id}/memories?day=&limit=`
- `POST /npc/{npc_id}/dialogue`
- `GET/POST /npc/{npc_id}/attitude/{other_id}`
- `POST /npc/{npc_id}/act?day=&hour=`

## Configuration
Constants in `backend/engine/npc.py`: `ATTITUDE_MIN/MAX`, `DEFAULT_SHORT_TTL_DAYS`, `PROMOTE_IMPORTANCE`, `MAX_RETRIEVED_MEMORIES`.