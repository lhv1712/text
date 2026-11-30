import json
from sqlalchemy.orm import Session

from backend.database.models import (
    Character,
    CharacterAttribute,
    GameSave,
    PlayerProfile,
    PlayerSkill,
)
from backend.engine.backgrounds import BACKGROUNDS, BASE_ATTRIBUTES


def _calc_max_hp(level: int) -> int:
    return 100 + (level - 1) * 10


def _calc_max_stamina(level: int) -> int:
    return 100 + (level - 1) * 5


def create_character(db: Session, name: str, background: str, location_id: int | None) -> Character:
    if background not in BACKGROUNDS:
        raise ValueError(f"Unknown background: {background}")

    bg = BACKGROUNDS[background]
    attrs = dict(BASE_ATTRIBUTES)
    for attr, bonus in bg["bonuses"].items():
        attrs[attr] += bonus

    char = Character(
        name=name,
        character_type="player",
        background=background,
        location_id=location_id,
        hp=100,
        max_hp=100,
        stamina=100,
        max_stamina=100,
        morale=100,
        max_morale=100,
        level=1,
        experience=0,
        reputation=0,
    )
    db.add(char)
    db.flush()

    for attr_name, value in attrs.items():
        db.add(CharacterAttribute(character_id=char.id, attribute_name=attr_name, value=value))

    profile = PlayerProfile(character_id=char.id, gold=bg["gold"], current_location_id=location_id)
    db.add(profile)
    db.flush()

    db.add(PlayerSkill(player_id=profile.id, skill_name=bg["skill"], level=1))
    db.commit()
    db.refresh(char)
    return char


def load_character(db: Session, character_id: int) -> dict:
    char = db.query(Character).filter(Character.id == character_id).first()
    if not char:
        raise ValueError(f"Character {character_id} not found")

    profile = db.query(PlayerProfile).filter(PlayerProfile.character_id == char.id).first()
    attrs = {a.attribute_name: a.value for a in char.attributes}
    skills = [
        {"skill_name": s.skill_name, "level": s.level}
        for s in db.query(PlayerSkill).filter(PlayerSkill.player_id == profile.id).all()
    ]

    return {
        "id": char.id,
        "name": char.name,
        "background": char.background,
        "level": char.level,
        "experience": char.experience,
        "hp": char.hp,
        "max_hp": char.max_hp,
        "stamina": char.stamina,
        "max_stamina": char.max_stamina,
        "morale": char.morale,
        "max_morale": char.max_morale,
        "reputation": char.reputation,
        "attributes": attrs,
        "gold": profile.gold,
        "skills": skills,
    }


def save_character(db: Session, character_id: int, save_name: str = "autosave") -> GameSave:
    char = db.query(Character).filter(Character.id == character_id).first()
    if not char:
        raise ValueError(f"Character {character_id} not found")

    profile = db.query(PlayerProfile).filter(PlayerProfile.character_id == char.id).first()
    snapshot = {
        "character": load_character(db, character_id),
        "world_day": profile.world_day,
        "world_time": profile.world_time,
    }
    save = GameSave(
        name=save_name,
        save_data=json.dumps(snapshot),
        world_day=profile.world_day,
        world_time=profile.world_time,
    )
    db.add(save)
    db.commit()
    db.refresh(save)
    return save


def add_experience(db: Session, character_id: int, amount: int) -> Character:
    char = db.query(Character).filter(Character.id == character_id).first()
    if not char:
        raise ValueError(f"Character {character_id} not found")

    char.experience += amount
    threshold = char.level * 100
    while char.experience >= threshold:
        char.experience -= threshold
        char.level += 1
        char.max_hp = _calc_max_hp(char.level)
        char.max_stamina = _calc_max_stamina(char.level)
        char.hp = char.max_hp
        char.stamina = char.max_stamina
        threshold = char.level * 100

    db.commit()
    db.refresh(char)
    return char