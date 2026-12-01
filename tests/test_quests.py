import uuid

import pytest
from fastapi.testclient import TestClient

from backend.database.connection import SessionLocal
from backend.database.models import (
    Character,
    PlayerInventory,
    PlayerProfile,
    QuestInstance,
    WorldState,
)
from backend.quests import engine as quest_engine
from backend.main import app

client = TestClient(app)


@pytest.fixture()
def db():
    session = SessionLocal()
    yield session
    session.rollback()
    session.close()


def _make_player(db, name: str, location_id: int | None = None):
    resp = client.post(
        "/characters",
        json={"name": name, "background": "binh_dan", "location_id": location_id},
    )
    assert resp.status_code == 201
    char_id = resp.json()["id"]
    profile = (
        db.query(PlayerProfile).filter(PlayerProfile.character_id == char_id).first()
    )
    return char_id, profile.id, profile


def _create_quest(**overrides):
    unique = uuid.uuid4().hex[:8]
    payload = {
        "name": f"Quest {unique}",
        "quest_type": "exploration",
        "description": "test",
        "objectives": [
            {
                "objective_text": f"Reach somewhere {unique}",
                "objective_type": "reach_location",
                "required_count": 1,
            }
        ],
        "prerequisites": [],
        "rewards": [],
        "failure_conditions": [],
        "branches": [],
        "time_window": {},
    }
    payload.update(overrides)
    return client.post("/quests", json=payload)


# ---------------------------------------------------------------- definitions


def test_create_and_validate(db):
    resp = _create_quest()
    assert resp.status_code == 201
    quest = resp.json()
    assert quest["objectives"][0]["objective_type"] == "reach_location"

    dup = client.post(
        "/quests",
        json={
            "name": quest["name"],
            "quest_type": "exploration",
            "objectives": [{"objective_text": "x", "objective_type": "flag"}],
        },
    )
    assert dup.status_code == 400
    assert "duplicate" in dup.json()["detail"]

    bad = _create_quest(
        objectives=[{"objective_text": "x", "objective_type": "nonsense"}]
    )
    assert bad.status_code == 400


def test_list_and_available(db):
    _create_quest()
    resp = client.get("/quests")
    assert resp.status_code == 200
    assert len(resp.json()) >= 1


# ---------------------------------------------------------------- prerequisites


def test_accept_requires_prerequisites(db):
    _, player_id, _ = _make_player(db, "PrereqHero")
    locked = _create_quest(prerequisites=[{"type": "level_min", "value": 5}])
    quest_id = locked.json()["id"]

    resp = client.post(f"/quests/{quest_id}/accept", json={"player_id": player_id})
    assert resp.status_code == 400
    assert "prerequisites" in resp.json()["detail"]

    open_quest = _create_quest(prerequisites=[{"type": "level_min", "value": 1}])
    resp = client.post(
        f"/quests/{open_quest.json()['id']}/accept", json={"player_id": player_id}
    )
    assert resp.status_code == 201
    assert resp.json()["status"] == "active"


def test_accept_duplicate_active_rejected(db):
    _, player_id, _ = _make_player(db, "DupHero")
    quest_id = _create_quest().json()["id"]
    first = client.post(f"/quests/{quest_id}/accept", json={"player_id": player_id})
    assert first.status_code == 201
    second = client.post(f"/quests/{quest_id}/accept", json={"player_id": player_id})
    assert second.status_code == 400


# ---------------------------------------------------------------- progress + complete


def test_progress_and_complete_applies_rewards_once(db):
    char_id, player_id, profile = _make_player(db, "RewardHero")
    quest_id = _create_quest(
        rewards=[
            {"type": "gold", "amount": 50},
            {"type": "item", "name": "Sword", "count": 1},
            {"type": "experience", "amount": 150},
        ]
    ).json()["id"]

    instance = client.post(
        f"/quests/{quest_id}/accept", json={"player_id": player_id}
    ).json()
    instance_id = instance["id"]
    objective_id = instance["objectives"][0]["id"]

    resp = client.post(
        f"/quests/instances/{instance_id}/objectives/{objective_id}/progress",
        json={"delta": 1},
    )
    assert resp.status_code == 200
    assert resp.json()["is_completed"] == 1

    gold_before = profile.gold
    resp = client.post(f"/quests/instances/{instance_id}/complete")
    assert resp.status_code == 200
    assert resp.json()["status"] == "completed"

    db.expire_all()
    profile = db.query(PlayerProfile).filter(PlayerProfile.id == player_id).first()
    char = db.query(Character).filter(Character.id == char_id).first()
    assert profile.gold == gold_before + 50
    sword = (
        db.query(PlayerInventory)
        .filter(
            PlayerInventory.player_id == player_id,
            PlayerInventory.item_name == "Sword",
        )
        .first()
    )
    assert sword is not None and sword.quantity == 1
    assert char.level == 2

    again = client.post(f"/quests/instances/{instance_id}/complete")
    assert again.status_code == 400
    db.rollback()


def test_complete_blocked_until_all_required_objectives(db):
    _, player_id, _ = _make_player(db, "MultiHero")
    u = uuid.uuid4().hex[:6]
    quest_id = _create_quest(
        objectives=[
            {"objective_text": f"A {u}", "objective_type": "flag", "required_count": 1},
            {"objective_text": f"B {u}", "objective_type": "flag", "required_count": 1},
        ]
    ).json()["id"]
    instance = client.post(
        f"/quests/{quest_id}/accept", json={"player_id": player_id}
    ).json()
    iid = instance["id"]
    a, b = instance["objectives"]

    client.post(
        f"/quests/instances/{iid}/objectives/{a['id']}/progress", json={"delta": 1}
    )
    blocked = client.post(f"/quests/instances/{iid}/complete")
    assert blocked.status_code == 400

    client.post(
        f"/quests/instances/{iid}/objectives/{b['id']}/progress", json={"delta": 1}
    )
    done = client.post(f"/quests/instances/{iid}/complete")
    assert done.status_code == 200


def test_group_objectives_are_alternatives(db):
    _, player_id, _ = _make_player(db, "GroupHero")
    u = uuid.uuid4().hex[:6]
    quest_id = _create_quest(
        objectives=[
            {
                "objective_text": f"Path A {u}",
                "objective_type": "flag",
                "objective_group": "route",
            },
            {
                "objective_text": f"Path B {u}",
                "objective_type": "flag",
                "objective_group": "route",
            },
        ]
    ).json()["id"]
    instance = client.post(
        f"/quests/{quest_id}/accept", json={"player_id": player_id}
    ).json()
    iid = instance["id"]
    first_obj = instance["objectives"][0]

    client.post(
        f"/quests/instances/{iid}/objectives/{first_obj['id']}/progress",
        json={"delta": 1},
    )
    done = client.post(f"/quests/instances/{iid}/complete")
    assert done.status_code == 200


# ---------------------------------------------------------------- failure


def test_deadline_failure(db):
    _, player_id, profile = _make_player(db, "LateHero")
    quest_id = _create_quest(
        failure_conditions=["deadline_day"],
        time_window={"deadline_day": 1},
    ).json()["id"]
    instance = client.post(
        f"/quests/{quest_id}/accept", json={"player_id": player_id}
    ).json()

    profile.world_day = 5
    db.commit()

    failed = quest_engine.evaluate_failure(
        db, quest_engine.get_instance(db, instance["id"]), 5
    )
    assert failed is True
    db.expire_all()
    inst = db.query(QuestInstance).filter(QuestInstance.id == instance["id"]).first()
    assert inst.status == "failed"
    db.rollback()


def test_abandon(db):
    _, player_id, _ = _make_player(db, "QuitHero")
    quest_id = _create_quest().json()["id"]
    instance = client.post(
        f"/quests/{quest_id}/accept", json={"player_id": player_id}
    ).json()
    resp = client.post(f"/quests/instances/{instance['id']}/abandon")
    assert resp.status_code == 200
    assert resp.json()["status"] == "abandoned"


# ---------------------------------------------------------------- branching


def test_branch_sets_flag_and_unlocks_next(db):
    _, player_id, _ = _make_player(db, "BranchHero")
    next_quest_id = _create_quest(
        name=f"Next {uuid.uuid4().hex[:6]}",
        prerequisites=[{"type": "flag", "key": "met_a"}],
    ).json()["id"]

    quest_id = _create_quest(
        branches=[
            {"objective_order": 0, "set_flags": {"met_a": "1"}, "next_quest_id": next_quest_id}
        ]
    ).json()["id"]

    instance = client.post(
        f"/quests/{quest_id}/accept", json={"player_id": player_id}
    ).json()
    iid = instance["id"]
    obj = instance["objectives"][0]
    client.post(
        f"/quests/instances/{iid}/objectives/{obj['id']}/progress", json={"delta": 1}
    )

    flag = (
        db.query(WorldState)
        .filter(WorldState.key == "flag:met_a")
        .first()
    )
    assert flag is not None and flag.value == "1"

    available = client.get("/quests/available", params={"player_id": player_id})
    ids = [q["id"] for q in available.json()]
    assert next_quest_id in ids


# ---------------------------------------------------------------- generator


def test_generate_draft_with_mock(db):
    _, player_id, _ = _make_player(db, "GenHero")
    resp = client.post(
        "/quests/generate", json={"player_id": player_id, "quest_type": "dynamic"}
    )
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data["draft"], dict)
    assert data["valid"] is True
    assert data["runtime"] == "mock"