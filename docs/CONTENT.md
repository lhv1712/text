# Content & Seed Data

Canonical content lives in `data/seed/*.json` and is loaded by `scripts/seed.py` (idempotent upsert by name).

## Files
- `items.json` – `{name, item_type, base_price, weight, is_equipment, effects, description}`.
- `locations.json` – `{regions:[{name,description}], locations:[{name,region,type,x,y,defense}]}`.
- `factions.json` – `[{name, description}]`.
- `quests.json` – `[{name, description, quest_type, objectives, prerequisites, rewards, failure_conditions, branches, time_window}]`.
- `npcs.json` – `[{name, location, personality, summary, schedule:{location,start_hour,end_hour,activity}}]`.

## Rules
- Names are unique keys; re-running seed adds nothing.
- AI never writes canonical content; it only drafts quests (validated by code).
- Keep content small and coherent with the setting (ancient China).

## Add content
1. Edit/add JSON under `data/seed/`.
2. `python scripts/seed.py`.
3. Re-run to confirm idempotency (0 added).