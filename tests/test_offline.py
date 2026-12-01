import uuid

import pytest
from fastapi.testclient import TestClient

from backend.ai import runtime as rt
from backend.database.connection import SessionLocal
from backend.database.models import Location, PlayerProfile, WorldRegion
from backend.main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def force_mock(monkeypatch):
    monkeypatch.setattr(rt, "_runtime", rt.MockRuntime())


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


def _make_location(db):
    unique = uuid.uuid4().hex[:6]
    region = WorldRegion(name=f"R {unique}")
    db.add(region)
    db.flush()
    loc = Location(
        name=f"City {unique}", region_id=region.id, location_type="city", x=0, y=0
    )
    db.add(loc)
    db.commit()
    db.refresh(loc)
    return loc.id


def test_offline_full_flow(db):
    _, player_id, profile = _make_player(db, "OfflineHero")
    loc_id = _make_location(db)

    # AI offline (mock) returns valid JSON
    ai = client.post("/ai/generate-json", json={"prompt": "look", "max_tokens": 64}).json()
    assert ai["runtime"] == "mock"
    assert isinstance(ai["json"], dict)

    # Quest flow offline
    quest = client.post(
        "/quests",
        json={
            "name": f"Q {uuid.uuid4().hex[:6]}",
            "quest_type": "exploration",
            "objectives": [{"objective_text": f"Go {uuid.uuid4().hex[:6]}", "objective_type": "flag"}],
        },
    ).json()
    inst = client.post(
        f"/quests/{quest['id']}/accept", json={"player_id": player_id}
    ).json()
    oid = inst["objectives"][0]["id"]
    client.post(
        f"/quests/instances/{inst['id']}/objectives/{oid}/progress",
        json={"delta": 1},
    )

    # Trade offline
    item_id = client.post(
        "/economy/items",
        json={"name": f"Item {uuid.uuid4().hex[:6]}", "item_type": "misc", "base_price": 5},
    ).json()["id"]
    profile.gold = 100
    db.commit()
    buy = client.post(
        "/economy/buy",
        json={"player_id": player_id, "item_id": item_id, "location_id": loc_id, "count": 1, "day": 1},
    )
    assert buy.status_code == 200

    # Simulation offline
    sim = client.post("/simulation/day", json={"day": 1, "seed": 3}).json()
    assert sim["errors"] == []
    db.rollback()