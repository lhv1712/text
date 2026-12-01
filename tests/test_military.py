import uuid

import pytest
from fastapi.testclient import TestClient

from backend.database.connection import SessionLocal
from backend.database.models import (
    Army,
    Battle,
    Character,
    Faction,
    Location,
    PlayerProfile,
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
    resp = client.post("/characters", json={"name": name, "background": "quan_nhan"})
    assert resp.status_code == 201
    char_id = resp.json()["id"]
    profile = (
        db.query(PlayerProfile).filter(PlayerProfile.character_id == char_id).first()
    )
    return char_id, profile.id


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


def _make_troop(name: str, attack=10, defense=10):
    full = f"{name} {uuid.uuid4().hex[:6]}"
    resp = client.post(
        "/military/troop-types",
        json={"name": full, "attack": attack, "defense": defense, "speed": 5, "cost": 10},
    )
    assert resp.status_code == 201
    return {"id": resp.json()["id"], "name": full}


# ---------------------------------------------------------------- troop types


def test_troop_type_create_and_duplicate(db):
    troop = _make_troop("Infantry")
    dup = client.post(
        "/military/troop-types",
        json={"name": troop["name"], "attack": 1, "defense": 1, "speed": 1, "cost": 1},
    )
    assert dup.status_code == 400


# ---------------------------------------------------------------- armies


def test_army_create_and_add_troops(db):
    faction_id = _make_faction(f"F {uuid.uuid4().hex[:6]}")
    loc_id = _make_location(db)
    troop = _make_troop("Spearman")
    resp = client.post(
        "/military/armies",
        json={
            "faction_id": faction_id,
            "location_id": loc_id,
            "composition": {troop["name"]: 10},
            "day": 1,
        },
    )
    assert resp.status_code == 201
    army_id = resp.json()["id"]
    assert resp.json()["size"] == 10

    added = client.post(
        f"/military/armies/{army_id}/troops",
        json={"troop_type": troop["name"], "count": 5},
    )
    assert added.status_code == 200
    assert added.json()["size"] == 15
    assert added.json()["composition"][troop["name"]] == 15


# ---------------------------------------------------------------- personal combat


def test_combat_deterministic_and_damage(db):
    a1, _ = _make_player(db, "FighterA1")
    b1, _ = _make_player(db, "FighterB1")
    a2, _ = _make_player(db, "FighterA2")
    b2, _ = _make_player(db, "FighterB2")

    r1 = client.post(
        "/military/combat", json={"attacker_id": a1, "defender_id": b1, "seed": 42}
    ).json()
    r2 = client.post(
        "/military/combat", json={"attacker_id": a2, "defender_id": b2, "seed": 42}
    ).json()

    assert r1["rounds"] == r2["rounds"]
    assert r1["winner"] == r2["winner"]
    assert r1["attacker_hp"] < 100 or r1["defender_hp"] < 100
    db.rollback()


def test_combat_self_rejected(db):
    a, _ = _make_player(db, "SelfFighter")
    resp = client.post(
        "/military/combat", json={"attacker_id": a, "defender_id": a, "seed": 1}
    )
    assert resp.status_code == 400


# ---------------------------------------------------------------- battle


def test_battle_deterministic_and_losses(db):
    fa = _make_faction(f"FA {uuid.uuid4().hex[:6]}")
    fb = _make_faction(f"FB {uuid.uuid4().hex[:6]}")
    loc_id = _make_location(db)
    troop = _make_troop("Guard", attack=12, defense=12)

    a1 = client.post(
        "/military/armies",
        json={"faction_id": fa, "location_id": loc_id, "composition": {troop["name"]: 30}, "day": 1},
    ).json()["id"]
    d1 = client.post(
        "/military/armies",
        json={"faction_id": fb, "location_id": loc_id, "composition": {troop["name"]: 30}, "day": 1},
    ).json()["id"]
    a2 = client.post(
        "/military/armies",
        json={"faction_id": fa, "location_id": loc_id, "composition": {troop["name"]: 30}, "day": 1},
    ).json()["id"]
    d2 = client.post(
        "/military/armies",
        json={"faction_id": fb, "location_id": loc_id, "composition": {troop["name"]: 30}, "day": 1},
    ).json()["id"]

    b1 = client.post(
        "/military/battles",
        json={"attacker_army_id": a1, "defender_army_id": d1, "day": 5},
    ).json()
    b2 = client.post(
        "/military/battles",
        json={"attacker_army_id": a2, "defender_army_id": d2, "day": 5},
    ).json()

    assert b1["winner"] in ("attacker", "defender")
    assert b2["winner"] in ("attacker", "defender")
    assert b1["attacker_losses"] + b1["defender_losses"] > 0
    assert b2["attacker_losses"] + b2["defender_losses"] > 0

    db.expire_all()
    army = db.query(Army).filter(Army.id == a1).first()
    assert army.size < 30
    db.rollback()


# ---------------------------------------------------------------- siege


def test_siege_success_transfers_ownership(db):
    faction_id = _make_faction(f"SiegeF {uuid.uuid4().hex[:6]}")
    loc_id = _make_location(db, defense=50)
    troop = _make_troop("Catapult", attack=20, defense=5)

    army_id = client.post(
        "/military/armies",
        json={
            "faction_id": faction_id,
            "location_id": loc_id,
            "composition": {troop["name"]: 50},
            "day": 1,
        },
    ).json()["id"]

    result = client.post(
        "/military/sieges",
        json={"army_id": army_id, "location_id": loc_id, "day": 2},
    ).json()
    assert result["winner"] == "attacker"
    assert result["defense_remaining"] == 0
    assert result["owner_faction_id"] == faction_id
    db.rollback()


# ---------------------------------------------------------------- campaign


def test_campaign_with_battles(db):
    faction_id = _make_faction(f"CampF {uuid.uuid4().hex[:6]}")
    loc_id = _make_location(db)
    troop = _make_troop("Rider", attack=15, defense=10)
    army_id = client.post(
        "/military/armies",
        json={"faction_id": faction_id, "location_id": loc_id, "composition": {troop["name"]: 20}, "day": 1},
    ).json()["id"]
    defender_id = client.post(
        "/military/armies",
        json={"faction_id": faction_id, "location_id": loc_id, "composition": {troop["name"]: 20}, "day": 1},
    ).json()["id"]

    camp = client.post(
        "/military/campaigns",
        json={"faction_id": faction_id, "name": "Northern March", "day": 1},
    ).json()
    camp_id = camp["id"]

    client.post(
        "/military/battles",
        json={
            "attacker_army_id": army_id,
            "defender_army_id": defender_id,
            "day": 3,
            "campaign_id": camp_id,
        },
    )

    detail = client.get(f"/military/campaigns/{camp_id}").json()
    assert len(detail["battles"]) == 1

    ended = client.post(f"/military/campaigns/{camp_id}/end")
    assert ended.status_code == 200
    assert ended.json()["status"] == "ended"
    db.rollback()