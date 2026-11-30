import pytest
from fastapi.testclient import TestClient

from backend.main import app
from backend.database.connection import SessionLocal
from backend.engine.backgrounds import BACKGROUNDS, BASE_ATTRIBUTES
from backend.engine.character import add_experience

client = TestClient(app)


@pytest.fixture()
def db():
    session = SessionLocal()
    yield session
    session.rollback()
    session.close()


def test_create_character_all_backgrounds(db):
    for bg_key, bg in BACKGROUNDS.items():
        resp = client.post("/characters", json={"name": f"Hero_{bg_key}", "background": bg_key})
        assert resp.status_code == 201
        data = resp.json()
        expected = dict(BASE_ATTRIBUTES)
        for attr, bonus in bg["bonuses"].items():
            expected[attr] += bonus
        assert data["attributes"] == expected
        assert data["gold"] == bg["gold"]
        assert data["level"] == 1
        assert data["hp"] == 100
        db.rollback()


def test_create_character_invalid_background():
    resp = client.post("/characters", json={"name": "Bad", "background": "invalid"})
    assert resp.status_code == 400


def test_attributes_not_settable_via_request():
    resp = client.post("/characters", json={
        "name": "Cheater",
        "background": "binh_dan",
        "attributes": {"STR": 999},
    })
    assert resp.status_code == 201
    data = resp.json()
    assert data["attributes"]["STR"] == 12


def test_save_and_load_character(db):
    resp = client.post("/characters", json={"name": "Saver", "background": "thu_sinh"})
    char_id = resp.json()["id"]

    save_resp = client.post(f"/characters/{char_id}/save", json={"name": "test_save"})
    assert save_resp.status_code == 201

    load_resp = client.get(f"/characters/{char_id}")
    assert load_resp.status_code == 200
    data = load_resp.json()
    assert data["name"] == "Saver"
    assert data["background"] == "thu_sinh"


def test_level_up_progression(db):
    resp = client.post("/characters", json={"name": "Leveler", "background": "quan_nhan"})
    char_id = resp.json()["id"]

    char = add_experience(db, char_id, 150)
    assert char.level == 2
    assert char.max_hp == 110
    assert char.max_stamina == 105
    assert char.hp == 110
    db.rollback()


def test_get_nonexistent_character():
    resp = client.get("/characters/99999")
    assert resp.status_code == 404