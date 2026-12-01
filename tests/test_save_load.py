import uuid

import pytest
from fastapi.testclient import TestClient

from backend.database.connection import SessionLocal
from backend.database.models import Character, PlayerProfile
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
    return char_id, profile


def test_save_and_load_restores_snapshot(db):
    unique = uuid.uuid4().hex[:6]
    char_id, profile = _make_player(db, f"SaveHero {unique}")

    profile.gold = 123
    char = db.query(Character).filter(Character.id == char_id).first()
    char.hp = 50
    db.commit()

    saved = client.post(
        f"/characters/{char_id}/save", json={"name": "autosave"}
    )
    assert saved.status_code == 201

    profile.gold = 999
    char = db.query(Character).filter(Character.id == char_id).first()
    char.hp = 10
    db.commit()

    loaded = client.post(f"/characters/{char_id}/load")
    assert loaded.status_code == 200
    data = loaded.json()
    assert data["gold"] == 123
    assert data["hp"] == 50
    db.rollback()


def test_load_without_save_is_noop(db):
    unique = uuid.uuid4().hex[:6]
    char_id, profile = _make_player(db, f"LoadHero {unique}")
    profile.gold = 77
    db.commit()

    loaded = client.post(f"/characters/{char_id}/load")
    assert loaded.status_code == 200
    assert loaded.json()["gold"] == 77
    db.rollback()