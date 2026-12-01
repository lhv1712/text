import uuid

import pytest
from fastapi.testclient import TestClient

from backend.database.connection import SessionLocal
from backend.database.models import (
    Character,
    Faction,
    PlayerProfile,
    WorldEvent,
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
    return char_id, profile.id


def _make_npc(db, name: str):
    unique = uuid.uuid4().hex[:6]
    char = Character(name=f"{name} {unique}", character_type="npc")
    db.add(char)
    db.commit()
    db.refresh(char)
    return char.id


def _create_faction(**overrides):
    payload = {"name": f"Faction {uuid.uuid4().hex[:8]}"}
    payload.update(overrides)
    return client.post("/factions", json=payload)


# ---------------------------------------------------------------- creation


def test_create_and_duplicate(db):
    resp = _create_faction(description="A guild")
    assert resp.status_code == 201
    fid = resp.json()["id"]

    dup = client.post("/factions", json={"name": resp.json()["name"]})
    assert dup.status_code == 400


def test_hierarchy_and_cycle(db):
    a = _create_faction().json()["id"]
    b = _create_faction().json()["id"]

    resp = client.post(f"/factions/{b}/parent", json={"parent_id": a})
    assert resp.status_code == 200
    assert resp.json()["parent_id"] == a

    self_parent = client.post(f"/factions/{a}/parent", json={"parent_id": a})
    assert self_parent.status_code == 400

    cycle = client.post(f"/factions/{a}/parent", json={"parent_id": b})
    assert cycle.status_code == 400


def test_leader_transfer_updates_membership(db):
    leader_char, _ = _make_player(db, "LeaderA")
    new_char, _ = _make_player(db, "LeaderB")
    fid = _create_faction(leader_id=leader_char).json()["id"]

    resp = client.post(f"/factions/{fid}/leader", json={"character_id": new_char})
    assert resp.status_code == 200
    assert resp.json()["leader_id"] == new_char

    db.expire_all()
    old = db.query(Character).filter(Character.id == leader_char).first()
    new = db.query(Character).filter(Character.id == new_char).first()
    assert old.faction_id is None
    assert new.faction_id == fid
    db.rollback()


# ---------------------------------------------------------------- territory


def test_territory_assign_persists_and_logs(db):
    from backend.database.models import Location, WorldRegion

    region = WorldRegion(name=f"R {uuid.uuid4().hex[:6]}")
    db.add(region)
    db.flush()
    loc = Location(
        name=f"City {uuid.uuid4().hex[:6]}",
        region_id=region.id,
        location_type="city",
        x=0,
        y=0,
    )
    db.add(loc)
    db.commit()
    db.refresh(loc)

    fid = _create_faction().json()["id"]
    resp = client.post(
        f"/factions/{fid}/territory", json={"location_id": loc.id}, params={"day": 3}
    )
    assert resp.status_code == 200
    assert resp.json()["owner_faction_id"] == fid

    events = (
        db.query(WorldEvent)
        .filter(WorldEvent.event_type == "political")
        .all()
    )
    assert any(e.location_id == loc.id for e in events)
    db.rollback()


# ---------------------------------------------------------------- relations


def test_relations_canonical_and_diplomacy(db):
    a = _create_faction().json()["id"]
    b = _create_faction().json()["id"]

    rel = client.post(
        "/factions/relations",
        json={
            "faction_a_id": a,
            "faction_b_id": b,
            "relation_type": "hostility",
            "value": -50,
            "world_day": 1,
        },
    )
    assert rel.status_code == 200
    assert rel.json()["value"] == -50

    # reverse lookup returns same canonical row
    reverse = client.get("/factions/relations", params={"a": b, "b": a})
    assert reverse.json()["value"] == -50

    war = client.post(f"/factions/{a}/war", json={"target_id": b}, params={"day": 2})
    assert war.status_code == 200
    assert war.json()["relation_type"] == "war"

    blocked = client.post(f"/factions/{a}/alliance", json={"target_id": b})
    assert blocked.status_code == 400

    peace = client.post(f"/factions/{a}/peace", json={"target_id": b}, params={"day": 3})
    assert peace.json()["relation_type"] == "neutral"

    ally = client.post(f"/factions/{a}/alliance", json={"target_id": b}, params={"day": 4})
    assert ally.json()["relation_type"] == "alliance"

    broken = client.post(
        f"/factions/{a}/break-alliance", json={"target_id": b}, params={"day": 5}
    )
    assert broken.json()["relation_type"] == "neutral"


def test_political_events_logged(db):
    a = _create_faction().json()["id"]
    b = _create_faction().json()["id"]
    client.post(f"/factions/{a}/war", json={"target_id": b}, params={"day": 1})
    events = (
        db.query(WorldEvent).filter(WorldEvent.event_type == "political").all()
    )
    assert len(events) >= 1
    db.rollback()


# ---------------------------------------------------------------- reputation


def test_reputation_bounded(db):
    _, player_id = _make_player(db, "RepHero")
    fid = _create_faction().json()["id"]

    resp = client.post(
        f"/factions/{fid}/reputation/{player_id}", json={"delta": 1000}
    )
    assert resp.json()["value"] == 100

    resp = client.post(
        f"/factions/{fid}/reputation/{player_id}", json={"delta": -1000}
    )
    assert resp.json()["value"] == -100


# ---------------------------------------------------------------- recruitment


def test_join_and_leave(db):
    char_id, player_id = _make_player(db, "JoinHero")
    fid = _create_faction().json()["id"]

    resp = client.post(f"/factions/{fid}/join", json={"character_id": char_id})
    assert resp.status_code == 200
    assert resp.json()["faction_id"] == fid

    # second join rejected
    again = client.post(f"/factions/{fid}/join", json={"character_id": char_id})
    assert again.status_code == 400

    # player reputation increased on join
    rep = client.get(f"/factions/{fid}/reputation/{player_id}")
    assert rep.json()["value"] == 10

    leave = client.post(f"/factions/{fid}/leave", json={"character_id": char_id})
    assert leave.status_code == 200
    assert leave.json()["faction_id"] is None

    rep = client.get(f"/factions/{fid}/reputation/{player_id}")
    assert rep.json()["value"] == 0


def test_leader_cannot_leave(db):
    leader_char, _ = _make_player(db, "BoundLeader")
    fid = _create_faction(leader_id=leader_char).json()["id"]
    resp = client.post(f"/factions/{fid}/leave", json={"character_id": leader_char})
    assert resp.status_code == 400


def test_members_listing(db):
    leader_char, _ = _make_player(db, "MemberLeader")
    npc_id = _make_npc(db, "MemberNPC")
    fid = _create_faction(leader_id=leader_char).json()["id"]
    client.post(f"/factions/{fid}/join", json={"character_id": npc_id})

    resp = client.get(f"/factions/{fid}/members")
    ids = [m["id"] for m in resp.json()]
    assert leader_char in ids
    assert npc_id in ids