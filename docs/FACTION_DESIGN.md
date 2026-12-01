# Faction & Politics Design (Phase 9)

## Overview
Factions with hierarchy, leadership, territory, inter-faction relations, deterministic diplomacy, recruitment, per-player reputation, and political events. Game Engine is source of truth; no AI in Phase 9.

## Data model
### factions (extended)
- `name`, `description`, `leader_id`, `reputation`, `parent_id` (self-FK, vassal/overlord)

### faction_relations
- `faction_a_id`, `faction_b_id` (canonical a<b), `relation_type` (alliance/hostility/war/neutral), `value`, `world_day`
- Unique (faction_a_id, faction_b_id)

### player_faction_reputation
- `player_id`, `faction_id`, `value` (bounded [-100,100]), unique (player_id, faction_id)

### reused
- `locations.owner_faction_id` for territory
- `characters.faction_id` for membership
- `world_events` (event_type='political') for political events

## Diplomacy actions (deterministic)
- declare_war -> war (-100), breaks alliance, logs event
- make_peace -> neutral (0), logs
- propose_alliance -> alliance (+100), rejected while at war, logs
- break_alliance -> neutral (0), logs
- adjust_relations -> clamp [-100,100], derives type from value when neutral

## Recruitment
- join_faction: reject if already in a faction; set faction_id; player +10 reputation; log
- leave_faction: reject if faction leader; clear faction_id; player -10 reputation; log
- transfer_leadership: old leader faction_id cleared, new leader set

## Territory
- assign_territory: set locations.owner_faction_id; log political event with location_id

## Hierarchy
- set_parent: rejects self and cycles (walks ancestry including the modified faction)

## API (`/factions`)
- POST /factions, GET /factions, GET /factions/{id}
- GET/POST /factions/relations
- POST /factions/{id}/leader, /parent, /territory; GET /{id}/territory, /{id}/members
- POST /factions/{id}/war | /peace | /alliance | /break-alliance
- GET/POST /factions/{id}/reputation/{player_id}
- POST /factions/{id}/join | /leave

## Constants
`backend/systems/faction.py`: RELATION_MIN/MAX, REPUTATION_MIN/MAX, JOIN/LEAVE reputation deltas, VALID_RELATION_TYPES.