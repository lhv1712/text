import uuid

import pytest
from fastapi.testclient import TestClient

from backend.database.connection import SessionLocal
from backend.database.models import (
    Army,
    Battle,
    Character,
    Item,
    Location,
    NpcProfile,
    PlayerProfile,
    Population,
    Road,
    WorldEvent,
    WorldRegion,
    WorldState,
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
    resp = client.post("/characters", json={"name": name, "background": "quan_nhan"})
    assert resp.status_code == 201
    char_id = resp.json()["id"]
    profile = (
        db.query(PlayerProfile).filter(PlayerProfile.character_id == char_id).first()
    )
    return char_id, profile.id, profile


def _make_region_location(db, with_road=False):
    unique = uuid.uuid4().hex[:6]
    region = WorldRegion(name=f"R {unique}")
    db.add(region)
    db.flush()
    a = Location(name=f"A {unique}", region_id=region.id, location_type="city", x=0, y=0)
    b = Location(name=f"B {unique}", region_id=region.id, location_type="town", x=10, y=0)
    db.add_all([a, b])
    db.flush()
    if with_road:
        db.add(Road(from_location_id=a.id, to_location_id=b.id, distance=10, road_type="main"))
    db.commit()
    db.refresh(a)
    db.refresh(b)
    return a.id, b.id


def _create_item(**overrides):
    payload = {"name": f"Item {uuid.uuid4().hex[:8]}", "item_type": "misc", "base_price": 10}
    payload.update(overrides)
    return client.post("/economy/items", json=payload)


def _create_faction(name: str):
    resp = client.post("/factions", json={"name": name})
    assert resp.status_code == 201
    return resp.json()["id"]


def _reset_world(db):
    db.query(Battle).delete()
    db.query(Army).delete()
    db.query(NpcProfile).delete()
    db.query(Population).delete()
    db.query(WorldEvent).delete()
    db.commit()


# ---------------------------------------------------------------- acceptance


def test_mvp_character_creation(db):
    char_id, _, _ = _make_player(db, "MVPChar")
    data = client.get(f"/characters/{char_id}").json()
    assert data["attributes"]
    assert len(data["skills"]) >= 1
    assert data["level"] == 1


def test_mvp_travel_and_clock(db):
    loc_a, loc_b = _make_region_location(db, with_road=True)
    resp = client.post(
        "/characters",
        json={"name": "MVPTravel", "background": "quan_nhan", "location_id": loc_a},
    )
    assert resp.status_code == 201
    player_id = resp.json()["player_id"]
    resp = client.post(
        "/world/travel",
        json={"player_id": player_id, "to_location_id": loc_b, "vehicle": "horse"},
    )
    assert resp.status_code == 200
    disc = client.get(f"/world/discoveries/{player_id}").json()
    assert any(d["location_id"] == loc_b for d in disc)
    clock = client.get("/world/clock", params={"player_id": player_id}).json()
    assert clock["world_day"] >= 1
    db.rollback()


def test_mvp_quest_reward_once(db):
    _, player_id, profile = _make_player(db, "MVPQuest")
    quest = client.post(
        "/quests",
        json={
            "name": f"Q {uuid.uuid4().hex[:6]}",
            "quest_type": "exploration",
            "objectives": [{"objective_text": f"Go {uuid.uuid4().hex[:6]}", "objective_type": "flag"}],
            "rewards": [{"type": "gold", "amount": 25}],
        },
    ).json()
    inst = client.post(
        f"/quests/{quest['id']}/accept", json={"player_id": player_id}
    ).json()
    oid = inst["objectives"][0]["id"]
    client.post(
        f"/quests/instances/{inst['id']}/objectives/{oid}/progress", json={"delta": 1}
    )
    gold_before = profile.gold
    done = client.post(f"/quests/instances/{inst['id']}/complete")
    assert done.status_code == 200
    db.expire_all()
    profile = db.query(PlayerProfile).filter(PlayerProfile.id == player_id).first()
    assert profile.gold == gold_before + 25
    again = client.post(f"/quests/instances/{inst['id']}/complete")
    assert again.status_code == 400
    db.rollback()


def test_mvp_trade_no_negative_gold(db):
    _, player_id, profile = _make_player(db, "MVPTrade")
    loc_a, _ = _make_region_location(db)
    item_id = _create_item(base_price=5).json()["id"]

    profile.gold = 0
    db.commit()
    buy = client.post(
        "/economy/buy",
        json={"player_id": player_id, "item_id": item_id, "location_id": loc_a, "count": 1, "day": 1},
    )
    assert buy.status_code == 400

    sell = client.post(
        "/economy/sell",
        json={"player_id": player_id, "item_id": item_id, "location_id": loc_a, "count": 1, "day": 1},
    )
    assert sell.status_code == 400
    db.rollback()


def test_mvp_faction_relations(db):
    a = _create_faction(f"FA {uuid.uuid4().hex[:6]}")
    b = _create_faction(f"FB {uuid.uuid4().hex[:6]}")
    war = client.post(f"/factions/{a}/war", json={"target_id": b}, params={"day": 1})
    assert war.json()["relation_type"] == "war"
    ally_blocked = client.post(f"/factions/{a}/alliance", json={"target_id": b})
    assert ally_blocked.status_code == 400
    peace = client.post(f"/factions/{a}/peace", json={"target_id": b}, params={"day": 2})
    assert peace.json()["relation_type"] == "neutral"


def test_mvp_combat(db):
    a, _, _ = _make_player(db, "MVPFighterA")
    b, _, _ = _make_player(db, "MVPFighterB")
    res = client.post(
        "/military/combat", json={"attacker_id": a, "defender_id": b, "seed": 11}
    ).json()
    assert res["winner"] in ("attacker", "defender")
    assert res["attacker_hp"] < 100 or res["defender_hp"] < 100
    db.rollback()


def test_mvp_item_registry(db):
    _, player_id, _ = _make_player(db, "MVPRegistry")
    before = db.query(Item).count()
    unregistered = client.post(
        "/economy/inventory", json={"player_id": player_id, "item_id": 99999, "count": 1}
    )
    assert unregistered.status_code == 404

    client.post("/quests/generate", json={"player_id": player_id, "quest_type": "dynamic"})
    db.expire_all()
    assert db.query(Item).count() == before
    db.rollback()


@pytest.mark.slow
def test_mvp_30_day_simulation(db):
    from backend.systems.simulator import check_consistency, simulate_day

    _reset_world(db)
    errors = []
    for day in range(1, 31):
        result = simulate_day(db, day, 7)
        if result.get("errors"):
            errors.append((day, result["errors"]))
    assert errors == []
    row = (
        db.query(WorldState)
        .filter(WorldState.key == "last_simulated_day")
        .first()
    )
    assert row is not None and row.value == "30"
    assert check_consistency(db) == []
    db.rollback()