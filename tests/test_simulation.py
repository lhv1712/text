import uuid

import pytest
from fastapi.testclient import TestClient

from backend.database.connection import SessionLocal
from backend.database.models import (
    Army,
    Battle,
    Character,
    Location,
    NpcProfile,
    PlayerProfile,
    Population,
    WorldEvent,
    WorldRegion,
)
from backend.main import app

client = TestClient(app)


@pytest.fixture()
def db():
    session = SessionLocal()
    yield session
    session.rollback()
    session.close()


def _make_player(db, name: str):
    resp = client.post("/characters", json={"name": name, "background": "binh_dan"})
    assert resp.status_code == 201
    char_id = resp.json()["id"]
    profile = (
        db.query(PlayerProfile).filter(PlayerProfile.character_id == char_id).first()
    )
    return char_id, profile.id, profile


def _make_faction(name: str):
    resp = client.post("/factions", json={"name": name})
    assert resp.status_code == 201
    return resp.json()["id"]


def _make_location(db, defense: int = 0):
    unique = uuid.uuid4().hex[:6]
    region = WorldRegion(name=f"R {unique}")
    db.add(region)
    db.flush()
    loc = Location(
        name=f"City {unique}",
        region_id=region.id,
        location_type="city",
        x=0,
        y=0,
        defense=defense,
    )
    db.add(loc)
    db.commit()
    db.refresh(loc)
    return loc.id


def _make_npc(db, name: str, location_id: int):
    unique = uuid.uuid4().hex[:6]
    char = Character(
        name=f"{name} {unique}", character_type="npc", location_id=location_id
    )
    db.add(char)
    db.commit()
    db.refresh(char)
    return char.id


# ---------------------------------------------------------------- tick


def test_simulate_day_sets_status(db):
    resp = client.post("/simulation/day", json={"day": 3, "seed": 1})
    assert resp.status_code == 200
    assert resp.json()["day"] == 3
    status = client.get("/simulation/status").json()
    assert status["last_simulated_day"] == 3


def test_scheduler_processes_due_events(db):
    due = WorldEvent(
        name="Due",
        description="due event",
        event_type="world",
        world_day=1,
        world_time=0,
        is_processed=0,
    )
    future = WorldEvent(
        name="Future",
        description="future event",
        event_type="world",
        world_day=5,
        world_time=0,
        is_processed=0,
    )
    db.add_all([due, future])
    db.commit()

    result = client.post("/simulation/day", json={"day": 1, "seed": 1}).json()
    assert result["events_processed"] >= 1

    db.expire_all()
    assert db.query(WorldEvent).filter(WorldEvent.id == due.id).first().is_processed == 1
    assert db.query(WorldEvent).filter(WorldEvent.id == future.id).first().is_processed == 0
    db.rollback()


# ---------------------------------------------------------------- population


def test_population_grows(db):
    loc_id = _make_location(db)
    pop = Population(location_id=loc_id, size=100, growth_rate=5, last_updated_day=0)
    db.add(pop)
    db.commit()

    result = client.post("/simulation/day", json={"day": 1, "seed": 2}).json()
    assert result["population_updates"] >= 1

    db.expire_all()
    row = db.query(Population).filter(Population.id == pop.id).first()
    assert row.size != 100
    assert row.last_updated_day == 1
    db.rollback()


# ---------------------------------------------------------------- npc


def test_npc_moves_by_schedule(db):
    loc_a = _make_location(db)
    loc_b = _make_location(db)
    npc_id = _make_npc(db, "Walker", loc_a)
    client.post(f"/npc/{npc_id}/profile", json={"summary": "A walker"})
    client.post(
        f"/npc/{npc_id}/schedule",
        json={
            "location_id": loc_b,
            "start_hour": 0,
            "end_hour": 23,
            "activity": "Patrol",
        },
    )

    client.post("/simulation/day", json={"day": 1, "seed": 3})

    db.expire_all()
    char = db.query(Character).filter(Character.id == npc_id).first()
    assert char.location_id == loc_b
    db.rollback()


# ---------------------------------------------------------------- military


def test_military_simulation_creates_battle(db):
    fa = _make_faction(f"FA {uuid.uuid4().hex[:6]}")
    fb = _make_faction(f"FB {uuid.uuid4().hex[:6]}")
    loc = _make_location(db, defense=20)
    client.post(f"/factions/{fb}/territory", json={"location_id": loc}, params={"day": 1})
    client.post(f"/factions/{fa}/war", json={"target_id": fb}, params={"day": 1})

    client.post(
        "/military/troop-types",
        json={
            "name": f"Guard {uuid.uuid4().hex[:6]}",
            "attack": 15,
            "defense": 15,
            "speed": 5,
            "cost": 10,
        },
    )
    comp_name = client.get("/military/troop-types").json()[-1]["name"]
    client.post(
        "/military/armies",
        json={"faction_id": fa, "location_id": loc, "composition": {comp_name: 40}, "day": 1},
    )
    assert client.get("/military/armies").json(), "no army created"
    rel = client.get("/factions/relations", params={"a": fa, "b": fb}).json()
    assert rel["relation_type"] == "war", rel

    result = client.post("/simulation/day", json={"day": 2, "seed": 4}).json()
    assert len(result["battles"]) >= 1, result.get("errors")
    assert db.query(Battle).count() >= 1
    db.rollback()


# ---------------------------------------------------------------- economy


def test_economy_accrues_on_tick(db):
    _, player_id, profile = _make_player(db, "SimEarner")
    loc_id = _make_location(db)
    profile.gold = 5000
    db.commit()
    client.post(
        "/economy/businesses",
        json={"player_id": player_id, "location_id": loc_id, "business_type": "shop", "day": 1},
    )

    client.post("/simulation/day", json={"day": 5, "seed": 5})

    treasury = client.get("/economy/treasury", params={"player_id": player_id}).json()
    assert treasury["balance"] > 0
    db.rollback()


# ---------------------------------------------------------------- consistency


def test_consistency_clean(db):
    resp = client.get("/simulation/consistency")
    assert resp.status_code == 200
    assert resp.json()["issues"] == []


def test_simulation_deterministic_same_day(db):
    loc_id = _make_location(db)
    db.add(Population(location_id=loc_id, size=100, growth_rate=0, last_updated_day=0))
    db.commit()

    r1 = client.post("/simulation/day", json={"day": 2, "seed": 99}).json()
    # reset population to replay
    db.expire_all()
    pop = db.query(Population).filter(Population.location_id == loc_id).first()
    pop.size = 100
    pop.last_updated_day = 0
    db.commit()

    r2 = client.post("/simulation/day", json={"day": 2, "seed": 99}).json()
    assert r1["population_updates"] == r2["population_updates"]
    assert r1["events_processed"] == r2["events_processed"]
    db.rollback()