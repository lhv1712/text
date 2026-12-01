import importlib.util
from pathlib import Path

import pytest

from backend.database.connection import SessionLocal
from backend.database.models import Faction, Item, Location, Quest

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("seed", ROOT / "scripts" / "seed.py")
seed = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(seed)


@pytest.fixture()
def db():
    session = SessionLocal()
    yield session
    session.rollback()
    session.close()


def test_seed_idempotent(db):
    seed.seed_items(db)
    seed.seed_locations(db)
    seed.seed_factions(db)
    seed.seed_quests(db)
    seed.seed_npcs(db)

    items = db.query(Item).count()
    locations = db.query(Location).count()
    factions = db.query(Faction).count()
    quests = db.query(Quest).count()

    # second run must not add duplicates
    assert seed.seed_items(db) == 0
    assert seed.seed_locations(db) == 0
    assert seed.seed_factions(db) == 0
    assert seed.seed_quests(db) == 0
    seed.seed_npcs(db)

    assert db.query(Item).count() == items
    assert db.query(Location).count() == locations
    assert db.query(Faction).count() == factions
    assert db.query(Quest).count() == quests
    assert db.query(Item).filter(Item.name == "Iron Sword").first() is not None
    db.rollback()