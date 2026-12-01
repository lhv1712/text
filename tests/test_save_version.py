import uuid

import pytest
from fastapi.testclient import TestClient

from backend.core.version import SAVE_VERSION
from backend.database.connection import SessionLocal
from backend.database.models import GameSave, PlayerProfile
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


def _latest_save(db):
    return db.query(GameSave).order_by(GameSave.id.desc()).first()


def test_save_writes_version(db):
    char_id, _ = _make_player(db, f"VerHero {uuid.uuid4().hex[:6]}")
    client.post(f"/characters/{char_id}/save", json={"name": "autosave"})
    db.expire_all()
    assert _latest_save(db).save_version == SAVE_VERSION
    db.rollback()


def test_legacy_save_loads(db):
    char_id, _ = _make_player(db, f"LegacyHero {uuid.uuid4().hex[:6]}")
    client.post(f"/characters/{char_id}/save", json={"name": "autosave"})
    db.expire_all()
    save = _latest_save(db)
    save.save_version = 0
    db.commit()

    loaded = client.post(f"/characters/{char_id}/load")
    assert loaded.status_code == 200
    db.rollback()


def test_future_save_rejected(db):
    char_id, _ = _make_player(db, f"FutureHero {uuid.uuid4().hex[:6]}")
    client.post(f"/characters/{char_id}/save", json={"name": "autosave"})
    db.expire_all()
    save = _latest_save(db)
    save.save_version = SAVE_VERSION + 10
    db.commit()

    loaded = client.post(f"/characters/{char_id}/load")
    assert loaded.status_code == 400
    db.rollback()