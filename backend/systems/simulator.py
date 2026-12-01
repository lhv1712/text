import logging
import random

from sqlalchemy.orm import Session

from backend.database.models import (
    Army,
    Battle,
    Character,
    Faction,
    FactionRelation,
    Location,
    NpcProfile,
    PlayerProfile,
    Population,
    WorldEvent,
    WorldState,
)
from backend.engine import npc as npc_engine
from backend.systems import economy, faction as faction_engine, military

logger = logging.getLogger("systems.simulator")

MAX_EVENTS_PER_TICK = 50
MAX_NPC_ACTIONS = 100
MAX_BATTLES_PER_TICK = 10
POP_GROWTH_MIN = -5
POP_GROWTH_MAX = 10
LAST_DAY_KEY = "last_simulated_day"


def _get_last_day(db: Session) -> int:
    row = db.query(WorldState).filter(WorldState.key == LAST_DAY_KEY).first()
    if not row:
        return 0
    try:
        return int(row.value)
    except (TypeError, ValueError):
        return 0


def _set_last_day(db: Session, day: int) -> None:
    row = db.query(WorldState).filter(WorldState.key == LAST_DAY_KEY).first()
    if row:
        row.value = str(day)
    else:
        db.add(WorldState(key=LAST_DAY_KEY, value=str(day), description="Last simulated world day"))
    db.commit()


# ---------------------------------------------------------------- sub-steps


def _run_scheduler(db: Session, day: int) -> int:
    due = (
        db.query(WorldEvent)
        .filter(WorldEvent.is_processed == 0, WorldEvent.world_day <= day)
        .order_by(WorldEvent.world_day.asc(), WorldEvent.world_time.asc())
        .limit(MAX_EVENTS_PER_TICK)
        .all()
    )
    for event in due:
        event.is_processed = 1
    db.commit()
    return len(due)


def _simulate_npcs(db: Session, day: int) -> list[dict]:
    profiles = db.query(NpcProfile).limit(MAX_NPC_ACTIONS).all()
    actions = []
    for profile in profiles:
        npc = profile.npc
        if not npc:
            continue
        action = npc_engine.decide_npc_action(db, npc.id, day, 0)
        if action.get("action_type") == "follow_schedule" and action.get("location_id"):
            npc.location_id = action["location_id"]
        actions.append({"npc_id": npc.id, **action})
    db.commit()
    return actions


def _simulate_factions(db: Session, day: int, rng: random.Random) -> int:
    relations = db.query(FactionRelation).all()
    changed = 0
    for rel in relations:
        if rng.random() < 0.1:
            delta = rng.choice([-5, 5])
            new_value = max(-100, min(100, rel.value + delta))
            rtype = rel.relation_type
            if rtype == "neutral" and new_value != 0:
                rtype = "hostility" if new_value < 0 else "alliance"
            rel.value = new_value
            rel.relation_type = rtype
            rel.world_day = day
            changed += 1
    db.commit()
    return changed


def _simulate_military(db: Session, day: int, rng: random.Random) -> list[dict]:
    battles = []
    armies = db.query(Army).order_by(Army.id.desc()).all()
    for army in armies:
        if len(battles) >= MAX_BATTLES_PER_TICK:
            break
        wars = (
            db.query(FactionRelation)
            .filter(
                FactionRelation.relation_type == "war",
                ((FactionRelation.faction_a_id == army.faction_id)
                 | (FactionRelation.faction_b_id == army.faction_id)),
            )
            .all()
        )
        if not wars:
            continue
        enemy_ids = [
            r.faction_b_id if r.faction_a_id == army.faction_id else r.faction_a_id
            for r in wars
        ]
        target_loc = (
            db.query(Location)
            .filter(Location.owner_faction_id.in_(enemy_ids))
            .first()
        )
        if not target_loc:
            continue
        if army.location_id != target_loc.id:
            army.location_id = target_loc.id
            db.commit()
        result = military.resolve_siege(db, army.id, target_loc.id, day)
        battles.append(result)
    return battles


def _simulate_economy(db: Session, day: int) -> int:
    profiles = db.query(PlayerProfile).all()
    for profile in profiles:
        economy.accrue_economy(db, profile.id, day, commit=False)
    db.commit()
    return len(profiles)


def _simulate_population(db: Session, day: int, rng: random.Random) -> int:
    rows = db.query(Population).all()
    for row in rows:
        growth = row.growth_rate + rng.randint(POP_GROWTH_MIN, POP_GROWTH_MAX)
        row.size = max(0, row.size + growth)
        row.last_updated_day = day
    db.commit()
    return len(rows)


# ---------------------------------------------------------------- consistency


def check_consistency(db: Session) -> list[str]:
    issues: list[str] = []

    for loc in db.query(Location).all():
        if loc.owner_faction_id is not None:
            if not db.query(Faction).filter(Faction.id == loc.owner_faction_id).first():
                issues.append(f"location {loc.id} has unknown owner faction {loc.owner_faction_id}")

    for army in db.query(Army).all():
        if not db.query(Faction).filter(Faction.id == army.faction_id).first():
            issues.append(f"army {army.id} has unknown faction {army.faction_id}")
        if not db.query(Location).filter(Location.id == army.location_id).first():
            issues.append(f"army {army.id} has unknown location {army.location_id}")

    for pop in db.query(Population).all():
        if not db.query(Location).filter(Location.id == pop.location_id).first():
            issues.append(f"population {pop.id} has unknown location {pop.location_id}")

    for battle in db.query(Battle).all():
        if battle.attacker_army_id and not db.query(Army).filter(Army.id == battle.attacker_army_id).first():
            issues.append(f"battle {battle.id} has unknown attacker army {battle.attacker_army_id}")
        if battle.defender_army_id and not db.query(Army).filter(Army.id == battle.defender_army_id).first():
            issues.append(f"battle {battle.id} has unknown defender army {battle.defender_army_id}")
        if battle.location_id and not db.query(Location).filter(Location.id == battle.location_id).first():
            issues.append(f"battle {battle.id} has unknown location {battle.location_id}")

    for char in db.query(Character).all():
        if char.location_id is not None and not db.query(Location).filter(Location.id == char.location_id).first():
            issues.append(f"character {char.id} has unknown location {char.location_id}")

    return issues


# ---------------------------------------------------------------- orchestrator


def simulate_day(db: Session, day: int, seed: int | None = None) -> dict:
    rng = random.Random(seed if seed is not None else day)
    errors: list[str] = []

    def _run(name, fn):
        try:
            return fn()
        except Exception as exc:  # noqa: BLE001
            logger.exception("simulation step %s failed", name)
            errors.append(f"{name}: {exc}")
            return None

    events_processed = _run("scheduler", lambda: _run_scheduler(db, day)) or 0
    npc_actions = _run("npc", lambda: _simulate_npcs(db, day)) or []
    _run("factions", lambda: _simulate_factions(db, day, rng))
    battles = _run("military", lambda: _simulate_military(db, day, rng)) or []
    _run("economy", lambda: _simulate_economy(db, day))
    population_updates = _run("population", lambda: _simulate_population(db, day, rng)) or 0
    issues = check_consistency(db)
    _set_last_day(db, day)

    return {
        "day": day,
        "events_processed": events_processed,
        "npc_actions": npc_actions,
        "battles": battles,
        "population_updates": population_updates,
        "issues": issues,
        "errors": errors,
    }


def get_status(db: Session) -> dict:
    return {"last_simulated_day": _get_last_day(db)}


def list_populations(db: Session) -> list[dict]:
    rows = db.query(Population).order_by(Population.id.asc()).all()
    return [population_to_dict(p) for p in rows]


def population_to_dict(pop: Population) -> dict:
    return {
        "id": pop.id,
        "location_id": pop.location_id,
        "size": pop.size,
        "growth_rate": pop.growth_rate,
        "last_updated_day": pop.last_updated_day,
    }