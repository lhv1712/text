import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from backend.database.connection import SessionLocal
from backend.database.models import Character, Faction, Location, Quest, WorldRegion
from backend.engine import npc as npc_engine
from backend.quests import engine as quest_engine
from backend.systems import economy, faction as faction_engine

SEED = ROOT / "data" / "seed"


def _load(name):
    return json.loads((SEED / name).read_text(encoding="utf-8"))


def seed_items(db):
    added = 0
    for it in _load("items.json"):
        if economy.get_item_by_name(db, it["name"]):
            continue
        economy.create_item(
            db,
            it["name"],
            it["item_type"],
            it["base_price"],
            it.get("weight", 0),
            it.get("is_equipment", False),
            it.get("effects"),
            it.get("description"),
        )
        added += 1
    return added


def seed_locations(db):
    data = _load("locations.json")
    regions = {}
    for r in data["regions"]:
        region = db.query(WorldRegion).filter(WorldRegion.name == r["name"]).first()
        if not region:
            region = WorldRegion(name=r["name"], description=r.get("description"))
            db.add(region)
            db.flush()
        regions[r["name"]] = region
    db.commit()

    added = 0
    for loc in data["locations"]:
        if db.query(Location).filter(Location.name == loc["name"]).first():
            continue
        db.add(
            Location(
                name=loc["name"],
                region_id=regions[loc["region"]].id,
                location_type=loc["type"],
                x=loc["x"],
                y=loc["y"],
                defense=loc.get("defense", 0),
            )
        )
        added += 1
    db.commit()
    return added


def seed_factions(db):
    added = 0
    for f in _load("factions.json"):
        if db.query(Faction).filter(Faction.name == f["name"]).first():
            continue
        faction_engine.create_faction(db, f["name"], f.get("description"))
        added += 1
    return added


def seed_quests(db):
    added = 0
    for q in _load("quests.json"):
        if db.query(Quest).filter(Quest.name == q["name"]).first():
            continue
        quest_engine.create_quest(
            db,
            q["name"],
            q.get("description"),
            q["quest_type"],
            q["objectives"],
            q.get("prerequisites"),
            q.get("rewards"),
            q.get("failure_conditions"),
            q.get("branches"),
            q.get("time_window"),
        )
        added += 1
    return added


def seed_npcs(db):
    added = 0
    for n in _load("npcs.json"):
        loc = db.query(Location).filter(Location.name == n["location"]).first()
        if not loc:
            continue
        char = db.query(Character).filter(Character.name == n["name"]).first()
        if not char:
            char = Character(
                name=n["name"], character_type="npc", location_id=loc.id
            )
            db.add(char)
            db.commit()
            db.refresh(char)
            added += 1
        npc_engine.upsert_npc_profile(db, char.id, n.get("personality"), n.get("summary"))
        sched = n.get("schedule")
        if sched:
            existing = npc_engine.list_schedules(db, char.id)
            if not any(s.activity == sched["activity"] for s in existing):
                sched_loc = (
                    db.query(Location)
                    .filter(Location.name == sched["location"])
                    .first()
                )
                if sched_loc:
                    npc_engine.add_schedule(
                        db,
                        char.id,
                        sched_loc.id,
                        sched["start_hour"],
                        sched["end_hour"],
                        sched["activity"],
                    )
    return added


def main():
    db = SessionLocal()
    try:
        counts = {
            "items": seed_items(db),
            "locations": seed_locations(db),
            "factions": seed_factions(db),
            "quests": seed_quests(db),
            "npcs": seed_npcs(db),
        }
        print("Seed complete (added):", counts)
    finally:
        db.close()


if __name__ == "__main__":
    main()