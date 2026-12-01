import uuid

import pytest
from fastapi.testclient import TestClient

from backend.database.connection import SessionLocal
from backend.database.models import (
    Character,
    Location,
    NpcGoal,
    NpcMemory,
    WorldEvent,
    WorldRegion,
)
from backend.engine import npc as npc_engine
from backend.main import app

client = TestClient(app)


@pytest.fixture()
def db():
    session = SessionLocal()
    yield session
    session.rollback()
    session.close()


@pytest.fixture()
def world(db):
    unique = uuid.uuid4().hex[:8]
    region = WorldRegion(name=f"Region {unique}")
    db.add(region)
    db.flush()
    loc_a = Location(
        name=f"City A {unique}", region_id=region.id, location_type="city", x=0, y=0
    )
    loc_b = Location(
        name=f"City B {unique}", region_id=region.id, location_type="town", x=5, y=5
    )
    db.add_all([loc_a, loc_b])
    db.flush()

    npc = Character(
        name=f"NPC {unique}", character_type="npc", location_id=loc_a.id
    )
    db.add(npc)
    db.commit()
    db.refresh(npc)
    return {"region": region, "loc_a": loc_a, "loc_b": loc_b, "npc": npc}


def _make_player(name: str, location_id: int | None = None) -> int:
    resp = client.post(
        "/characters",
        json={"name": name, "background": "binh_dan", "location_id": location_id},
    )
    assert resp.status_code == 201
    return resp.json()["id"]


# ------------------------------------------------------------------ profile


def test_profile_crud(db, world):
    npc_id = world["npc"].id
    resp = client.post(
        f"/npc/{npc_id}/profile",
        json={"personality": {"brave": 8, "greedy": 3}, "summary": "A bold guard"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["personality"] == {"brave": 8, "greedy": 3}
    assert data["summary"] == "A bold guard"

    resp = client.get(f"/npc/{npc_id}/profile")
    assert resp.status_code == 200
    assert resp.json()["npc_id"] == npc_id


def test_profile_missing_npc_404():
    resp = client.post("/npc/99999/profile", json={"summary": "x"})
    assert resp.status_code == 404


# ------------------------------------------------------------------ goals


def test_goals_add_and_complete(db, world):
    npc_id = world["npc"].id
    resp = client.post(
        f"/npc/{npc_id}/goals",
        json={"goal_text": "Get rich", "goal_type": "wealth", "priority": 5},
    )
    assert resp.status_code == 201
    goal_id = resp.json()["id"]

    resp = client.post(f"/npc/{npc_id}/goals/{goal_id}/complete")
    assert resp.status_code == 200
    assert resp.json()["status"] == "done"

    goals = npc_engine.list_goals(db, npc_id)
    assert any(g.id == goal_id and g.status == "done" for g in goals)
    db.rollback()


# ------------------------------------------------------------------ schedule


def test_schedule_lookup(db, world):
    npc_id = world["npc"].id
    resp = client.post(
        f"/npc/{npc_id}/schedule",
        json={
            "location_id": world["loc_b"].id,
            "start_hour": 8,
            "end_hour": 18,
            "activity": "Work at market",
        },
    )
    assert resp.status_code == 201

    resp = client.get(f"/npc/{npc_id}/schedule", params={"hour": 10})
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 1
    assert data[0]["activity"] == "Work at market"

    resp = client.get(f"/npc/{npc_id}/schedule", params={"hour": 3})
    assert resp.json() == []


def test_schedule_invalid_hours(db, world):
    resp = client.post(
        f"/npc/{world['npc'].id}/schedule",
        json={
            "location_id": world["loc_a"].id,
            "start_hour": 30,
            "end_hour": 40,
            "activity": "bad",
        },
    )
    assert resp.status_code == 400


# ------------------------------------------------------------------ memory


def test_memory_record_promote_decay(db, world):
    npc_id = world["npc"].id
    mem = npc_engine.record_memory(
        db, npc_id, "Saw the emperor", importance=9, world_day=1
    )
    assert mem.memory_type == "short"
    assert mem.decay_at_day == 1 + npc_engine.DEFAULT_SHORT_TTL_DAYS

    promoted = npc_engine.promote_memory(db, mem.id)
    assert promoted.memory_type == "long"
    assert promoted.promoted == 1
    assert promoted.decay_at_day is None

    short = npc_engine.record_memory(
        db, npc_id, "Ate breakfast", importance=1, world_day=1
    )
    removed = npc_engine.decay_memories(db, npc_id, 100)
    assert removed == 1
    assert (
        db.query(NpcMemory).filter(NpcMemory.id == short.id).first() is None
    )
    db.rollback()


def test_retrieve_ranks_by_importance(db, world):
    npc_id = world["npc"].id
    npc_engine.record_memory(db, npc_id, "minor", importance=1, world_day=1)
    npc_engine.record_memory(db, npc_id, "major", importance=9, world_day=1)
    memories = npc_engine.retrieve_memories(db, npc_id, 1)
    assert memories[0].memory_text == "major"
    db.rollback()


# ------------------------------------------------------------------ perception


def test_perception_blocks_unwitnessed_event(db, world):
    npc = world["npc"]
    event_elsewhere = WorldEvent(
        name="Distant battle",
        description="A battle far away",
        event_type="battle",
        world_day=1,
        world_time=0,
        location_id=world["loc_b"].id,
        is_processed=0,
    )
    result = npc_engine.record_witnessed_event(db, npc, event_elsewhere)
    assert result is None
    assert db.query(NpcMemory).filter(NpcMemory.npc_id == npc.id).count() == 0
    db.rollback()


def test_perception_records_co_present_event(db, world):
    npc = world["npc"]
    event_here = WorldEvent(
        name="Local festival",
        description="A festival in town",
        event_type="festival",
        world_day=1,
        world_time=0,
        location_id=world["loc_a"].id,
        is_processed=0,
    )
    result = npc_engine.record_witnessed_event(db, npc, event_here)
    assert result is not None
    assert result.source_event_id is None  # unsaved event has no id
    assert result.location_id == world["loc_a"].id
    db.rollback()


# ------------------------------------------------------------------ attitude


def test_attitude_bounds(db, world):
    npc_id = world["npc"].id
    player_id = _make_player("AttitudeTester")
    assert npc_engine.adjust_attitude(db, npc_id, player_id, 1000) == 100
    assert npc_engine.adjust_attitude(db, npc_id, player_id, -1000) == -100
    db.rollback()


def test_attitude_endpoint(db, world):
    npc_id = world["npc"].id
    player_id = _make_player("AttitudeApi")
    resp = client.post(f"/npc/{npc_id}/attitude/{player_id}", json={"delta": 20})
    assert resp.status_code == 200
    assert resp.json()["attitude"] == 20
    resp = client.get(f"/npc/{npc_id}/attitude/{player_id}")
    assert resp.json()["attitude"] == 20


# ------------------------------------------------------------------ dialogue


def test_dialogue_fallback_with_mock_runtime(db, world):
    npc_id = world["npc"].id
    player_id = _make_player("Talker", location_id=world["loc_a"].id)
    resp = client.post(
        f"/npc/{npc_id}/dialogue",
        json={"player_id": player_id, "message": "Hello there"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["reply"]
    assert data["runtime"] == "mock"
    assert data["used_memories"] == []
    # interaction memory recorded for the NPC (co-present)
    assert db.query(NpcMemory).filter(NpcMemory.npc_id == npc_id).count() >= 1
    db.rollback()


def test_dialogue_missing_npc_404():
    resp = client.post("/npc/99999/dialogue", json={"player_id": 1, "message": "hi"})
    assert resp.status_code == 404


# ------------------------------------------------------------------ autonomous action


def test_autonomous_action_follows_schedule(db, world):
    npc_id = world["npc"].id
    client.post(
        f"/npc/{npc_id}/schedule",
        json={
            "location_id": world["loc_b"].id,
            "start_hour": 8,
            "end_hour": 18,
            "activity": "Work",
        },
    )
    resp = client.post(f"/npc/{npc_id}/act", params={"day": 1, "hour": 10})
    assert resp.status_code == 200
    data = resp.json()
    assert data["action_type"] == "follow_schedule"
    assert data["activity"] == "Work"


def test_autonomous_action_idle(db, world):
    npc_id = world["npc"].id
    resp = client.post(f"/npc/{npc_id}/act", params={"day": 1, "hour": 3})
    assert resp.json()["action_type"] == "idle"


def test_autonomous_action_pursues_goal(db, world):
    npc_id = world["npc"].id
    client.post(f"/npc/{npc_id}/profile", json={"summary": "A seeker"})
    goal_resp = client.post(
        f"/npc/{npc_id}/goals",
        json={"goal_text": "Find treasure", "goal_type": "wealth"},
    )
    goal_id = goal_resp.json()["id"]
    npc_engine.set_current_goal(db, npc_id, goal_id)
    resp = client.post(f"/npc/{npc_id}/act", params={"day": 1, "hour": 3})
    data = resp.json()
    assert data["action_type"] == "pursue_goal"
    assert data["goal_id"] == goal_id
    db.rollback()