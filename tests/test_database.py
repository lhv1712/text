import uuid

import pytest
from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError

from backend.database.connection import SessionLocal, engine
from backend.database.models import (
    Character,
    CharacterAttribute,
    Faction,
    Location,
    WorldRegion,
)


@pytest.fixture()
def db():
    session = SessionLocal()
    yield session
    session.rollback()
    session.close()


def test_all_tables_exist():
    inspector = inspect(engine)
    tables = set(inspector.get_table_names())
    expected = {
        "world_regions",
        "locations",
        "characters",
        "character_attributes",
        "factions",
        "faction_relations",
        "player_faction_reputation",
        "relationships",
        "player_profiles",
        "player_inventory",
        "items",
        "properties",
        "businesses",
        "player_treasury",
        "troop_types",
        "armies",
        "campaigns",
        "battles",
        "populations",
        "player_skills",
        "quests",
        "quest_instances",
        "quest_objectives",
        "world_events",
        "timeline_events",
        "npc_memory",
        "npc_profiles",
        "npc_goals",
        "npc_schedules",
        "story_logs",
        "world_state",
        "game_saves",
    }
    assert expected.issubset(tables), f"Missing tables: {expected - tables}"


def test_foreign_key_enforcement(db):
    with pytest.raises(IntegrityError):
        char = Character(
            name="Ghost",
            character_type="npc",
            location_id=99999,
        )
        db.add(char)
        db.commit()


def test_linked_insert_chain(db):
    unique = uuid.uuid4().hex[:8]
    region = WorldRegion(name=f"Test Region {unique}", description="A test region")
    db.add(region)
    db.flush()

    location = Location(
        name=f"Test City {unique}",
        region_id=region.id,
        location_type="city",
        x=10,
        y=20,
    )
    db.add(location)
    db.flush()

    character = Character(
        name=f"Test Hero {unique}",
        character_type="player",
        location_id=location.id,
    )
    db.add(character)
    db.flush()

    attr = CharacterAttribute(
        character_id=character.id,
        attribute_name="STR",
        value=15,
    )
    db.add(attr)
    db.commit()

    assert region.id is not None
    assert location.id is not None
    assert character.id is not None
    assert attr.id is not None
    assert attr.value == 15

    db.rollback()


def test_foreign_key_pragma_enabled():
    with engine.connect() as conn:
        result = conn.execute(text("PRAGMA foreign_keys")).scalar()
        assert result == 1, "Foreign key enforcement is not enabled"


def test_quest_engine_columns_exist():
    inspector = inspect(engine)
    quest_cols = {c["name"] for c in inspector.get_columns("quests")}
    objective_cols = {c["name"] for c in inspector.get_columns("quest_objectives")}
    assert {
        "objectives",
        "prerequisites",
        "rewards",
        "failure_conditions",
        "branches",
        "time_window",
    }.issubset(quest_cols)
    assert {
        "objective_type",
        "target_id",
        "required_count",
        "current_count",
        "objective_group",
    }.issubset(objective_cols)