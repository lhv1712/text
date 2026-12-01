from sqlalchemy.orm import Session

from backend.database.models import (
    Character,
    Faction,
    FactionRelation,
    Location,
    PlayerFactionReputation,
    PlayerProfile,
    WorldEvent,
)

RELATION_MIN = -100
RELATION_MAX = 100
REPUTATION_MIN = -100
REPUTATION_MAX = 100
JOIN_REPUTATION_DELTA = 10
LEAVE_REPUTATION_DELTA = -10

VALID_RELATION_TYPES = {"alliance", "hostility", "war", "neutral"}


def _clamp(value: int, low: int, high: int) -> int:
    return max(low, min(high, value))


def _canonical(a: int, b: int) -> tuple[int, int]:
    return (a, b) if a <= b else (b, a)


def _get_faction(db: Session, faction_id: int) -> Faction:
    faction = db.query(Faction).filter(Faction.id == faction_id).first()
    if not faction:
        raise ValueError(f"Faction {faction_id} not found")
    return faction


def _get_character(db: Session, character_id: int) -> Character:
    char = db.query(Character).filter(Character.id == character_id).first()
    if not char:
        raise ValueError(f"Character {character_id} not found")
    return char


def _player_profile_id(db: Session, character_id: int) -> int | None:
    profile = (
        db.query(PlayerProfile)
        .filter(PlayerProfile.character_id == character_id)
        .first()
    )
    return profile.id if profile else None


def _log_event(
    db: Session,
    name: str,
    description: str,
    world_day: int,
    location_id: int | None = None,
) -> WorldEvent:
    event = WorldEvent(
        name=name,
        description=description,
        event_type="political",
        world_day=world_day,
        world_time=0,
        location_id=location_id,
        is_processed=1,
    )
    db.add(event)
    return event


# ---------------------------------------------------------------- factions


def create_faction(
    db: Session,
    name: str,
    description: str | None = None,
    leader_id: int | None = None,
    parent_id: int | None = None,
) -> Faction:
    if db.query(Faction).filter(Faction.name == name).first():
        raise ValueError(f"duplicate faction name: {name}")
    if parent_id is not None:
        _get_faction(db, parent_id)

    faction = Faction(name=name, description=description, parent_id=parent_id)
    db.add(faction)
    db.flush()

    if leader_id is not None:
        leader = _get_character(db, leader_id)
        leader.faction_id = faction.id
        faction.leader_id = leader.id

    db.commit()
    db.refresh(faction)
    return faction


def get_faction(db: Session, faction_id: int) -> Faction:
    return _get_faction(db, faction_id)


def list_factions(db: Session) -> list[Faction]:
    return db.query(Faction).order_by(Faction.id.asc()).all()


def transfer_leadership(db: Session, faction_id: int, new_leader_id: int) -> Faction:
    faction = _get_faction(db, faction_id)
    new_leader = _get_character(db, new_leader_id)

    old_leader = (
        db.query(Character).filter(Character.id == faction.leader_id).first()
        if faction.leader_id
        else None
    )
    if old_leader and old_leader.id != new_leader.id:
        old_leader.faction_id = None

    new_leader.faction_id = faction.id
    faction.leader_id = new_leader.id
    db.commit()
    db.refresh(faction)
    return faction


def set_parent(db: Session, faction_id: int, parent_id: int | None) -> Faction:
    faction = _get_faction(db, faction_id)
    if parent_id is not None:
        if parent_id == faction_id:
            raise ValueError("faction cannot be its own parent")
        _get_faction(db, parent_id)
        cursor: int | None = parent_id
        seen = {faction_id}
        while cursor is not None:
            if cursor in seen:
                raise ValueError("cycle detected in faction hierarchy")
            seen.add(cursor)
            node = db.query(Faction).filter(Faction.id == cursor).first()
            cursor = node.parent_id if node else None

    faction.parent_id = parent_id
    db.commit()
    db.refresh(faction)
    return faction


# ---------------------------------------------------------------- territory


def assign_territory(
    db: Session, faction_id: int, location_id: int, world_day: int
) -> Location:
    faction = _get_faction(db, faction_id)
    location = db.query(Location).filter(Location.id == location_id).first()
    if not location:
        raise ValueError(f"Location {location_id} not found")

    location.owner_faction_id = faction.id
    _log_event(
        db,
        name=f"{faction.name} takes {location.name}",
        description=f"{faction.name} gained control of {location.name}.",
        world_day=world_day,
        location_id=location.id,
    )
    db.commit()
    db.refresh(location)
    return location


def get_territory(db: Session, faction_id: int) -> list[Location]:
    _get_faction(db, faction_id)
    return (
        db.query(Location)
        .filter(Location.owner_faction_id == faction_id)
        .order_by(Location.id.asc())
        .all()
    )


# ---------------------------------------------------------------- relations


def get_relation(db: Session, a: int, b: int) -> dict:
    _get_faction(db, a)
    _get_faction(db, b)
    a_id, b_id = _canonical(a, b)
    rel = (
        db.query(FactionRelation)
        .filter(
            FactionRelation.faction_a_id == a_id,
            FactionRelation.faction_b_id == b_id,
        )
        .first()
    )
    if not rel:
        return {
            "faction_a_id": a,
            "faction_b_id": b,
            "relation_type": "neutral",
            "value": 0,
            "world_day": None,
        }
    return relation_to_dict(rel)


def set_relation(
    db: Session, a: int, b: int, relation_type: str, value: int, world_day: int
) -> FactionRelation:
    if a == b:
        raise ValueError("cannot relate a faction to itself")
    if relation_type not in VALID_RELATION_TYPES:
        raise ValueError(f"invalid relation_type: {relation_type}")
    _get_faction(db, a)
    _get_faction(db, b)

    a_id, b_id = _canonical(a, b)
    rel = (
        db.query(FactionRelation)
        .filter(
            FactionRelation.faction_a_id == a_id,
            FactionRelation.faction_b_id == b_id,
        )
        .first()
    )
    if rel:
        rel.relation_type = relation_type
        rel.value = _clamp(value, RELATION_MIN, RELATION_MAX)
        rel.world_day = world_day
    else:
        rel = FactionRelation(
            faction_a_id=a_id,
            faction_b_id=b_id,
            relation_type=relation_type,
            value=_clamp(value, RELATION_MIN, RELATION_MAX),
            world_day=world_day,
        )
        db.add(rel)
    db.commit()
    db.refresh(rel)
    return rel


def adjust_relation(db: Session, a: int, b: int, delta: int, world_day: int) -> dict:
    current = get_relation(db, a, b)
    new_value = _clamp(current["value"] + delta, RELATION_MIN, RELATION_MAX)
    rtype = current["relation_type"]
    if rtype == "neutral" and new_value != 0:
        rtype = "hostility" if new_value < 0 else "alliance"
    set_relation(db, a, b, rtype, new_value, world_day)
    return get_relation(db, a, b)


def declare_war(db: Session, a: int, b: int, world_day: int) -> dict:
    set_relation(db, a, b, "war", RELATION_MIN, world_day)
    fa = _get_faction(db, a)
    fb = _get_faction(db, b)
    _log_event(
        db,
        name=f"{fa.name} declares war on {fb.name}",
        description=f"{fa.name} is now at war with {fb.name}.",
        world_day=world_day,
    )
    db.commit()
    return get_relation(db, a, b)


def make_peace(db: Session, a: int, b: int, world_day: int) -> dict:
    set_relation(db, a, b, "neutral", 0, world_day)
    fa = _get_faction(db, a)
    fb = _get_faction(db, b)
    _log_event(
        db,
        name=f"{fa.name} makes peace with {fb.name}",
        description=f"{fa.name} and {fb.name} are at peace.",
        world_day=world_day,
    )
    db.commit()
    return get_relation(db, a, b)


def propose_alliance(db: Session, a: int, b: int, world_day: int) -> dict:
    current = get_relation(db, a, b)
    if current["relation_type"] == "war":
        raise ValueError("cannot ally while at war")
    set_relation(db, a, b, "alliance", RELATION_MAX, world_day)
    fa = _get_faction(db, a)
    fb = _get_faction(db, b)
    _log_event(
        db,
        name=f"{fa.name} allies with {fb.name}",
        description=f"{fa.name} and {fb.name} formed an alliance.",
        world_day=world_day,
    )
    db.commit()
    return get_relation(db, a, b)


def break_alliance(db: Session, a: int, b: int, world_day: int) -> dict:
    set_relation(db, a, b, "neutral", 0, world_day)
    fa = _get_faction(db, a)
    fb = _get_faction(db, b)
    _log_event(
        db,
        name=f"{fa.name} breaks alliance with {fb.name}",
        description=f"The alliance between {fa.name} and {fb.name} ended.",
        world_day=world_day,
    )
    db.commit()
    return get_relation(db, a, b)


# ---------------------------------------------------------------- reputation


def get_player_reputation(db: Session, player_id: int, faction_id: int) -> int:
    _get_faction(db, faction_id)
    row = (
        db.query(PlayerFactionReputation)
        .filter(
            PlayerFactionReputation.player_id == player_id,
            PlayerFactionReputation.faction_id == faction_id,
        )
        .first()
    )
    return row.value if row else 0


def adjust_player_reputation(
    db: Session, player_id: int, faction_id: int, delta: int
) -> int:
    _get_faction(db, faction_id)
    row = (
        db.query(PlayerFactionReputation)
        .filter(
            PlayerFactionReputation.player_id == player_id,
            PlayerFactionReputation.faction_id == faction_id,
        )
        .first()
    )
    if row:
        row.value = _clamp(row.value + delta, REPUTATION_MIN, REPUTATION_MAX)
    else:
        row = PlayerFactionReputation(
            player_id=player_id,
            faction_id=faction_id,
            value=_clamp(delta, REPUTATION_MIN, REPUTATION_MAX),
        )
        db.add(row)
    db.commit()
    db.refresh(row)
    return row.value


# ---------------------------------------------------------------- recruitment


def join_faction(db: Session, character_id: int, faction_id: int, world_day: int) -> Character:
    char = _get_character(db, character_id)
    faction = _get_faction(db, faction_id)
    if char.faction_id is not None:
        raise ValueError("character already belongs to a faction")

    char.faction_id = faction.id
    player_id = _player_profile_id(db, character_id)
    if player_id is not None:
        adjust_player_reputation(db, player_id, faction.id, JOIN_REPUTATION_DELTA)
    _log_event(
        db,
        name=f"{char.name} joins {faction.name}",
        description=f"{char.name} joined {faction.name}.",
        world_day=world_day,
    )
    db.commit()
    db.refresh(char)
    return char


def leave_faction(db: Session, character_id: int, world_day: int) -> Character:
    char = _get_character(db, character_id)
    if char.faction_id is None:
        raise ValueError("character is not in a faction")

    faction = _get_faction(db, char.faction_id)
    if faction.leader_id == char.id:
        raise ValueError("leader must transfer leadership before leaving")

    char.faction_id = None
    player_id = _player_profile_id(db, character_id)
    if player_id is not None:
        adjust_player_reputation(db, player_id, faction.id, LEAVE_REPUTATION_DELTA)
    _log_event(
        db,
        name=f"{char.name} leaves {faction.name}",
        description=f"{char.name} left {faction.name}.",
        world_day=world_day,
    )
    db.commit()
    db.refresh(char)
    return char


def list_members(db: Session, faction_id: int) -> list[Character]:
    _get_faction(db, faction_id)
    return (
        db.query(Character)
        .filter(Character.faction_id == faction_id)
        .order_by(Character.id.asc())
        .all()
    )


# ---------------------------------------------------------------- serialization


def faction_to_dict(faction: Faction) -> dict:
    return {
        "id": faction.id,
        "name": faction.name,
        "description": faction.description,
        "leader_id": faction.leader_id,
        "reputation": faction.reputation,
        "parent_id": faction.parent_id,
    }


def relation_to_dict(rel: FactionRelation) -> dict:
    return {
        "faction_a_id": rel.faction_a_id,
        "faction_b_id": rel.faction_b_id,
        "relation_type": rel.relation_type,
        "value": rel.value,
        "world_day": rel.world_day,
    }


def reputation_to_dict(player_id: int, faction_id: int, value: int) -> dict:
    return {"player_id": player_id, "faction_id": faction_id, "value": value}