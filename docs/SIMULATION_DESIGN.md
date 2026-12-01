# World Simulator Design (Phase 12)

## Overview
Deterministic day-tick simulator advancing NPCs, factions, politics, military, economy, population; generates/schedules events; runs consistency checks. No AI per NPC (optional/off for notable events). Same day+seed → same outcome.

## Data model
### populations
- `location_id` (unique), `size`, `growth_rate`, `last_updated_day`

### reused
- `world_events` (scheduler), `world_state` (`last_simulated_day`), factions/relations, armies/battles, businesses/treasury, NPC profiles/schedules, locations.

## Tick order (`simulate_day(db, day, seed=None)`)
1. Scheduler — process due world_events (is_processed=0, world_day<=day), bounded MAX_EVENTS_PER_TICK.
2. NPC — `decide_npc_action` per profile (bounded); move to schedule location.
3. Faction/political — seeded relation drift; log political events.
4. Military — armies at war move to enemy location and siege/battle (bounded MAX_BATTLES_PER_TICK).
5. Economic — `economy.accrue_economy` per player.
6. Population — growth = growth_rate + seeded variance, clamp.
7. Consistency — `check_consistency` issues list.
- Sets `last_simulated_day`.

## Determinism
- `random.Random(seed or day)`; all randomness from this rng.
- Bounded loops prevent infinite simulation.

## Consistency checks
- location owner exists; army faction/location exist; population location exists; battle refs valid; character location valid.

## API (`/simulation`)
- POST /simulation/day (day, seed?)
- GET /simulation/status
- GET /simulation/consistency
- GET /simulation/populations

## Constants
`backend/systems/simulator.py`: MAX_EVENTS_PER_TICK, MAX_NPC_ACTIONS, MAX_BATTLES_PER_TICK,
POP_GROWTH_MIN/MAX, LAST_DAY_KEY.