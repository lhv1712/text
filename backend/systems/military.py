import json
import random

from sqlalchemy.orm import Session

from backend.database.models import (
    Army,
    Battle,
    Campaign,
    Character,
    CharacterAttribute,
    Faction,
    Item,
    Location,
    PlayerInventory,
    PlayerProfile,
    PlayerSkill,
    TroopType,
)

MAX_ROUNDS = 20
VAR_MIN = 0.85
VAR_MAX = 1.15


def _load(value):
    if value is None:
        return None
    try:
        return json.loads(value)
    except (json.JSONDecodeError, TypeError):
        return None


def _get_character(db: Session, character_id: int) -> Character:
    char = db.query(Character).filter(Character.id == character_id).first()
    if not char:
        raise ValueError(f"Character {character_id} not found")
    return char


def _get_army(db: Session, army_id: int) -> Army:
    army = db.query(Army).filter(Army.id == army_id).first()
    if not army:
        raise ValueError(f"Army {army_id} not found")
    return army


def _attr(db: Session, char: Character, name: str) -> int:
    row = (
        db.query(CharacterAttribute)
        .filter(
            CharacterAttribute.character_id == char.id,
            CharacterAttribute.attribute_name == name,
        )
        .first()
    )
    return row.value if row else 10


def _equipped_effects(db: Session, char: Character) -> dict:
    profile = (
        db.query(PlayerProfile)
        .filter(PlayerProfile.character_id == char.id)
        .first()
    )
    totals = {"attack": 0, "defense": 0}
    if not profile:
        return totals
    rows = (
        db.query(PlayerInventory, Item)
        .join(Item, PlayerInventory.item_id == Item.id)
        .filter(
            PlayerInventory.player_id == profile.id,
            PlayerInventory.is_equipped == 1,
        )
        .all()
    )
    for _inv, item in rows:
        effects = _load(item.effects) or {}
        totals["attack"] += int(effects.get("attack", 0))
        totals["defense"] += int(effects.get("defense", 0))
    return totals


def _skill_bonus(db: Session, char: Character) -> int:
    profile = (
        db.query(PlayerProfile)
        .filter(PlayerProfile.character_id == char.id)
        .first()
    )
    if not profile:
        return 0
    skills = (
        db.query(PlayerSkill).filter(PlayerSkill.player_id == profile.id).all()
    )
    return max((s.level for s in skills), default=0) * 2


def _morale_factor(char: Character) -> float:
    if char.max_morale <= 0:
        return 0.5
    return 0.5 + (char.morale / char.max_morale) * 0.5


def _char_attack(db: Session, char: Character) -> float:
    equip = _equipped_effects(db, char)
    base = _attr(db, char, "STR") + equip["attack"] + _skill_bonus(db, char)
    return base * _morale_factor(char)


def _char_defense(db: Session, char: Character) -> float:
    equip = _equipped_effects(db, char)
    stamina_factor = 0.5 + (char.stamina / char.max_stamina) * 0.5 if char.max_stamina else 0.5
    return (equip["defense"] + _attr(db, char, "INT") * 0.2) * stamina_factor


def _variance(rng: random.Random) -> float:
    return VAR_MIN + rng.random() * (VAR_MAX - VAR_MIN)


# ---------------------------------------------------------------- personal combat


def resolve_combat(db: Session, attacker_id: int, defender_id: int, seed: int = 0) -> dict:
    attacker = _get_character(db, attacker_id)
    defender = _get_character(db, defender_id)
    if attacker.id == defender.id:
        raise ValueError("cannot fight oneself")

    rng = random.Random(seed)
    atk = _char_attack(db, attacker)
    def_atk = _char_attack(db, defender)
    atk_def = _char_defense(db, attacker)
    def_def = _char_defense(db, defender)

    rounds = []
    for _ in range(MAX_ROUNDS):
        dmg_to_defender = max(1, (atk - def_def) * _variance(rng))
        defender.hp = max(0, defender.hp - int(dmg_to_defender))
        dmg_to_attacker = max(1, (def_atk - atk_def) * _variance(rng))
        attacker.hp = max(0, attacker.hp - int(dmg_to_attacker))
        rounds.append(
            {
                "attacker_hp": attacker.hp,
                "defender_hp": defender.hp,
                "dmg_to_defender": int(dmg_to_defender),
                "dmg_to_attacker": int(dmg_to_attacker),
            }
        )
        if attacker.hp <= 0 or defender.hp <= 0:
            break

    if defender.hp <= 0 and attacker.hp > 0:
        winner = "attacker"
    elif attacker.hp <= 0 and defender.hp > 0:
        winner = "defender"
    else:
        winner = "attacker" if attacker.hp >= defender.hp else "defender"

    db.commit()
    return {
        "winner": winner,
        "rounds": rounds,
        "attacker_hp": attacker.hp,
        "defender_hp": defender.hp,
    }


# ---------------------------------------------------------------- troop types


def create_troop_type(
    db: Session,
    name: str,
    attack: int,
    defense: int,
    speed: int,
    cost: int,
    counter_vs: str | None = None,
    description: str | None = None,
) -> TroopType:
    if db.query(TroopType).filter(TroopType.name == name).first():
        raise ValueError(f"duplicate troop type: {name}")
    tt = TroopType(
        name=name,
        attack=attack,
        defense=defense,
        speed=speed,
        cost=cost,
        counter_vs=counter_vs,
        description=description,
    )
    db.add(tt)
    db.commit()
    db.refresh(tt)
    return tt


def get_troop_type(db: Session, troop_type_id: int) -> TroopType:
    tt = db.query(TroopType).filter(TroopType.id == troop_type_id).first()
    if not tt:
        raise ValueError(f"Troop type {troop_type_id} not found")
    return tt


def list_troop_types(db: Session) -> list[TroopType]:
    return db.query(TroopType).order_by(TroopType.id.asc()).all()


def troop_type_to_dict(tt: TroopType) -> dict:
    return {
        "id": tt.id,
        "name": tt.name,
        "attack": tt.attack,
        "defense": tt.defense,
        "speed": tt.speed,
        "cost": tt.cost,
        "counter_vs": tt.counter_vs,
        "description": tt.description,
    }


# ---------------------------------------------------------------- armies


def _validate_composition(db: Session, composition: dict) -> None:
    for name, count in composition.items():
        if count < 0:
            raise ValueError("composition counts must be >= 0")
        if not db.query(TroopType).filter(TroopType.name == name).first():
            raise ValueError(f"unknown troop type: {name}")


def create_army(
    db: Session,
    faction_id: int,
    location_id: int,
    commander_id: int | None,
    composition: dict,
    day: int,
) -> Army:
    if not db.query(Faction).filter(Faction.id == faction_id).first():
        raise ValueError(f"Faction {faction_id} not found")
    if not db.query(Location).filter(Location.id == location_id).first():
        raise ValueError(f"Location {location_id} not found")
    _validate_composition(db, composition)
    if commander_id is not None:
        _get_character(db, commander_id)

    army = Army(
        faction_id=faction_id,
        location_id=location_id,
        commander_id=commander_id,
        size=sum(composition.values()),
        morale=100,
        composition=json.dumps(composition),
        created_day=day,
    )
    db.add(army)
    db.commit()
    db.refresh(army)
    return army


def add_troops(db: Session, army_id: int, troop_type: str, count: int) -> Army:
    if count <= 0:
        raise ValueError("count must be positive")
    army = _get_army(db, army_id)
    if not db.query(TroopType).filter(TroopType.name == troop_type).first():
        raise ValueError(f"unknown troop type: {troop_type}")
    comp = _load(army.composition) or {}
    comp[troop_type] = comp.get(troop_type, 0) + count
    army.composition = json.dumps(comp)
    army.size = sum(comp.values())
    db.commit()
    db.refresh(army)
    return army


def assign_commander(db: Session, army_id: int, character_id: int) -> Army:
    army = _get_army(db, army_id)
    _get_character(db, character_id)
    army.commander_id = character_id
    db.commit()
    db.refresh(army)
    return army


def army_power(db: Session, army: Army) -> float:
    comp = _load(army.composition) or {}
    power = 0.0
    for name, count in comp.items():
        tt = db.query(TroopType).filter(TroopType.name == name).first()
        if tt:
            power += count * (tt.attack + tt.defense)
    power *= army.morale / 100
    if army.commander_id:
        commander = db.query(Character).filter(Character.id == army.commander_id).first()
        if commander:
            power *= 1 + commander.level * 0.02
    return power


def get_army(db: Session, army_id: int) -> Army:
    return _get_army(db, army_id)


def list_armies(db: Session, faction_id: int | None = None) -> list[Army]:
    query = db.query(Army)
    if faction_id is not None:
        query = query.filter(Army.faction_id == faction_id)
    return query.order_by(Army.id.asc()).all()


def army_to_dict(army: Army) -> dict:
    return {
        "id": army.id,
        "faction_id": army.faction_id,
        "location_id": army.location_id,
        "commander_id": army.commander_id,
        "size": army.size,
        "morale": army.morale,
        "composition": _load(army.composition) or {},
        "created_day": army.created_day,
    }


# ---------------------------------------------------------------- losses


def _apply_losses(army: Army, losses: int) -> int:
    old_size = army.size
    if losses <= 0 or old_size <= 0:
        return 0
    losses = min(losses, old_size)
    comp = _load(army.composition) or {}
    remaining = losses
    for name in list(comp.keys()):
        if remaining <= 0:
            break
        remove = comp[name] * losses // old_size
        remove = min(remove, comp[name], remaining)
        comp[name] -= remove
        remaining -= remove
    for name in list(comp.keys()):
        if remaining <= 0:
            break
        take = min(comp[name], remaining)
        comp[name] -= take
        remaining -= take
    army.composition = json.dumps(comp)
    army.size = sum(comp.values())
    return old_size - army.size


# ---------------------------------------------------------------- battle


def resolve_battle(
    db: Session,
    attacker_army_id: int,
    defender_army_id: int,
    day: int,
    campaign_id: int | None = None,
) -> dict:
    attacker = _get_army(db, attacker_army_id)
    defender = _get_army(db, defender_army_id)
    if attacker.id == defender.id:
        raise ValueError("cannot battle itself")

    rng = random.Random(attacker.id * 100000 + defender.id * 1000 + day)
    attacker_losses = 0
    defender_losses = 0

    for _ in range(MAX_ROUNDS):
        atk_power = army_power(db, attacker)
        def_power = army_power(db, defender)
        total = atk_power + def_power or 1.0
        attacker_hit = int(defender.size * (atk_power / total) * 0.3 * _variance(rng))
        defender_hit = int(attacker.size * (def_power / total) * 0.3 * _variance(rng))
        attacker_losses += _apply_losses(attacker, defender_hit)
        defender_losses += _apply_losses(defender, attacker_hit)
        attacker.morale = max(0, attacker.morale - 5)
        defender.morale = max(0, defender.morale - 5)
        if attacker.size <= 0 or defender.size <= 0 or attacker.morale <= 0 or defender.morale <= 0:
            break

    if defender.size <= 0 or defender.morale <= 0:
        winner = "attacker"
    elif attacker.size <= 0 or attacker.morale <= 0:
        winner = "defender"
    else:
        winner = "attacker" if army_power(db, attacker) >= army_power(db, defender) else "defender"

    battle = Battle(
        campaign_id=campaign_id,
        attacker_army_id=attacker.id,
        defender_army_id=defender.id,
        winner=winner,
        attacker_losses=attacker_losses,
        defender_losses=defender_losses,
        world_day=day,
    )
    db.add(battle)
    db.commit()
    db.refresh(battle)
    return battle_to_dict(battle)


# ---------------------------------------------------------------- siege


def resolve_siege(
    db: Session,
    army_id: int,
    location_id: int,
    day: int,
    campaign_id: int | None = None,
) -> dict:
    army = _get_army(db, army_id)
    location = db.query(Location).filter(Location.id == location_id).first()
    if not location:
        raise ValueError(f"Location {location_id} not found")

    rng = random.Random(army.id * 100000 + location.id * 1000 + day)
    attacker_losses = 0
    defense = location.defense

    for _ in range(MAX_ROUNDS):
        if defense <= 0 or army.size <= 0:
            break
        atk_power = army_power(db, army)
        defense_hit = max(1, int(atk_power * 0.2 * _variance(rng)))
        defense = max(0, defense - defense_hit)
        loss = int(defense * 0.1 * _variance(rng)) + 1
        attacker_losses += _apply_losses(army, loss)
        army.morale = max(0, army.morale - 3)

    winner = "attacker" if defense <= 0 and army.size > 0 else "defender"
    if winner == "attacker":
        location.owner_faction_id = army.faction_id
    location.defense = defense

    battle = Battle(
        campaign_id=campaign_id,
        attacker_army_id=army.id,
        defender_army_id=None,
        location_id=location.id,
        winner=winner,
        attacker_losses=attacker_losses,
        defender_losses=0,
        world_day=day,
    )
    db.add(battle)
    db.commit()
    db.refresh(battle)
    result = battle_to_dict(battle)
    result["defense_remaining"] = defense
    result["owner_faction_id"] = location.owner_faction_id
    return result


# ---------------------------------------------------------------- campaign


def create_campaign(db: Session, faction_id: int, name: str, day: int) -> Campaign:
    if not db.query(Faction).filter(Faction.id == faction_id).first():
        raise ValueError(f"Faction {faction_id} not found")
    camp = Campaign(faction_id=faction_id, name=name, start_day=day, status="active")
    db.add(camp)
    db.commit()
    db.refresh(camp)
    return camp


def end_campaign(db: Session, campaign_id: int) -> Campaign:
    camp = db.query(Campaign).filter(Campaign.id == campaign_id).first()
    if not camp:
        raise ValueError(f"Campaign {campaign_id} not found")
    camp.status = "ended"
    db.commit()
    db.refresh(camp)
    return camp


def list_campaigns(db: Session, faction_id: int | None = None) -> list[Campaign]:
    query = db.query(Campaign)
    if faction_id is not None:
        query = query.filter(Campaign.faction_id == faction_id)
    return query.order_by(Campaign.id.asc()).all()


def get_campaign(db: Session, campaign_id: int) -> dict:
    camp = db.query(Campaign).filter(Campaign.id == campaign_id).first()
    if not camp:
        raise ValueError(f"Campaign {campaign_id} not found")
    battles = db.query(Battle).filter(Battle.campaign_id == campaign_id).all()
    return {
        **campaign_to_dict(camp),
        "battles": [battle_to_dict(b) for b in battles],
    }


def campaign_to_dict(camp: Campaign) -> dict:
    return {
        "id": camp.id,
        "faction_id": camp.faction_id,
        "name": camp.name,
        "start_day": camp.start_day,
        "status": camp.status,
    }


# ---------------------------------------------------------------- serialization


def battle_to_dict(battle: Battle) -> dict:
    return {
        "id": battle.id,
        "campaign_id": battle.campaign_id,
        "attacker_army_id": battle.attacker_army_id,
        "defender_army_id": battle.defender_army_id,
        "location_id": battle.location_id,
        "winner": battle.winner,
        "attacker_losses": battle.attacker_losses,
        "defender_losses": battle.defender_losses,
        "world_day": battle.world_day,
    }