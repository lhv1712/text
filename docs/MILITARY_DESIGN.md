# Combat & Military Design (Phase 11)

## Overview
Code-authoritative combat and warfare. Deterministic seeded resolution; AI may propose tactics but the engine computes (RULE-02/04/05). No AI required in Phase 11.

## Data model
### locations (extended)
- `defense` (fortification strength)

### troop_types
- `name` (unique), `attack`, `defense`, `speed`, `cost`, `counter_vs`, `description`

### armies
- `faction_id`, `location_id`, `commander_id`, `size`, `morale`, `composition` (JSON troop_type→count), `created_day`

### campaigns
- `faction_id`, `name`, `start_day`, `status` (active/ended)

### battles
- `campaign_id` (nullable), `attacker_army_id`, `defender_army_id` (nullable), `location_id` (nullable), `winner`, `attacker_losses`, `defender_losses`, `world_day`

## Personal combat
- attack = (STR + equipped weapon attack + skill bonus) * morale_factor
- defense = (armor defense + INT*0.2) * stamina_factor
- damage = max(1, attack - defense) * variance(seeded 0.85–1.15)
- rounds ordered, stop on hp<=0 or MAX_ROUNDS; winner by hp.

## Army power
- Σ count*(attack+defense) * morale/100 * (1 + commander.level*0.02)

## Battle
- Seeded by (attacker_id, defender_id, day); each round both sides lose troops
  proportional to opposing power; morale -5/round; winner when size/morale depleted.
- Losses applied proportionally to composition; Battle row records totals.

## Siege
- Rounds reduce `location.defense` by army power; army loses troops; success when
  defense<=0 → `locations.owner_faction_id = army.faction_id`; Battle row logged.

## Campaign
- create/end; battles link via campaign_id; get_campaign returns battles.

## API (`/military`)
- POST/GET /troop-types
- POST/GET /armies; GET /armies/{id}; POST /armies/{id}/troops | /commander
- POST /combat
- POST /battles; POST /sieges; GET /battles?campaign_id=
- POST/GET /campaigns; GET /campaigns/{id}; POST /campaigns/{id}/end

## Constants
`backend/systems/military.py`: MAX_ROUNDS, VAR_MIN/MAX, morale/stamina factors.