import uuid

import pytest
from fastapi.testclient import TestClient

from backend.main import app
from backend.database.connection import SessionLocal
from backend.database.models import Location, PlayerProfile, Road, WorldRegion
from backend.world.travel import calc_duration

client = TestClient(app)


@pytest.fixture()
def db():
    session = SessionLocal()
    yield session
    session.rollback()
    session.close()


@pytest.fixture()
def seeded(db):
    unique = uuid.uuid4().hex[:8]
    region = WorldRegion(name=f"Region {unique}")
    db.add(region)
    db.flush()

    loc_a = Location(name=f"City A {unique}", region_id=region.id, location_type="city", x=0, y=0)
    loc_b = Location(name=f"City B {unique}", region_id=region.id, location_type="town", x=10, y=0)
    loc_c = Location(name=f"City C {unique}", region_id=region.id, location_type="village", x=50, y=50)
    db.add_all([loc_a, loc_b, loc_c])
    db.flush()

    road = Road(from_location_id=loc_a.id, to_location_id=loc_b.id, distance=10, road_type="main")
    db.add(road)
    db.commit()

    char_resp = client.post("/characters", json={"name": f"Hero {unique}", "background": "binh_dan", "location_id": loc_a.id})
    char_id = char_resp.json()["id"]
    profile = db.query(PlayerProfile).filter(PlayerProfile.character_id == char_id).first()

    return {"region": region, "loc_a": loc_a, "loc_b": loc_b, "loc_c": loc_c, "player_id": profile.id, "unique": unique}


def test_calc_duration_formula():
    assert calc_duration(10, "main", "walking", "normal") == 48
    assert calc_duration(10, "main", "horse", "normal") == 16
    assert calc_duration(10, "trail", "walking", "rain") == 135


def test_travel_connected(seeded):
    resp = client.post("/world/travel", json={
        "player_id": seeded["player_id"],
        "to_location_id": seeded["loc_b"].id,
        "vehicle": "horse",
        "condition": "normal",
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["from_"] == seeded["loc_a"].id
    assert data["to"] == seeded["loc_b"].id
    assert data["duration"] > 0


def test_travel_no_route(seeded):
    resp = client.post("/world/travel", json={
        "player_id": seeded["player_id"],
        "to_location_id": seeded["loc_c"].id,
    })
    assert resp.status_code == 400
    assert "No route" in resp.json()["detail"]


def test_travel_nonexistent_location(seeded):
    resp = client.post("/world/travel", json={
        "player_id": seeded["player_id"],
        "to_location_id": 99999,
    })
    assert resp.status_code == 404


def test_discovery_after_travel(seeded):
    client.post("/world/travel", json={
        "player_id": seeded["player_id"],
        "to_location_id": seeded["loc_b"].id,
    })
    resp = client.get(f"/world/discoveries/{seeded['player_id']}")
    assert resp.status_code == 200
    loc_ids = [d["location_id"] for d in resp.json()]
    assert seeded["loc_b"].id in loc_ids


def test_get_map(seeded):
    resp = client.get("/world/map")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["locations"]) >= 3
    assert len(data["roads"]) >= 1