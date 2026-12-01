import json

from sqlalchemy.orm import Session

from backend.database.models import (
    Business,
    Character,
    Item,
    Location,
    PlayerInventory,
    PlayerProfile,
    PlayerTreasury,
    Property,
)

SELL_RATIO = 0.6
DEFAULT_TAX_RATE = 10
PROPERTY_REFUND_RATIO = 0.5
BUSINESS_REFUND_RATIO = 0.5

PROPERTY_PRICES = {"house": 500, "land": 300, "shop": 800}
BUSINESS_PRICES = {"shop": 300, "inn": 400, "farm": 250}
BUSINESS_INCOME = {"shop": 30, "inn": 40, "farm": 20}

VALID_ITEM_TYPES = {
    "weapon",
    "armor",
    "food",
    "material",
    "consumable",
    "misc",
}


def _load(value):
    if value is None:
        return None
    try:
        return json.loads(value)
    except (json.JSONDecodeError, TypeError):
        return None


def _get_player(db: Session, player_id: int) -> PlayerProfile:
    profile = db.query(PlayerProfile).filter(PlayerProfile.id == player_id).first()
    if not profile:
        raise ValueError(f"Player {player_id} not found")
    return profile


def _get_item(db: Session, item_id: int) -> Item:
    item = db.query(Item).filter(Item.id == item_id).first()
    if not item:
        raise ValueError(f"Item {item_id} not found")
    return item


def _get_location(db: Session, location_id: int) -> Location:
    loc = db.query(Location).filter(Location.id == location_id).first()
    if not loc:
        raise ValueError(f"Location {location_id} not found")
    return loc


def _get_treasury(db: Session, player_id: int, create: bool = False) -> PlayerTreasury:
    treasury = (
        db.query(PlayerTreasury)
        .filter(PlayerTreasury.player_id == player_id)
        .first()
    )
    if treasury is None and create:
        treasury = PlayerTreasury(player_id=player_id, balance=0, last_accrued_day=0)
        db.add(treasury)
        db.flush()
    return treasury


# ---------------------------------------------------------------- items


def create_item(
    db: Session,
    name: str,
    item_type: str,
    base_price: int,
    weight: int = 0,
    is_equipment: bool = False,
    effects: dict | None = None,
    description: str | None = None,
) -> Item:
    if item_type not in VALID_ITEM_TYPES:
        raise ValueError(f"invalid item_type: {item_type}")
    if db.query(Item).filter(Item.name == name).first():
        raise ValueError(f"duplicate item name: {name}")

    item = Item(
        name=name,
        item_type=item_type,
        base_price=base_price,
        weight=weight,
        is_equipment=1 if is_equipment else 0,
        effects=json.dumps(effects) if effects else None,
        description=description,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def get_item(db: Session, item_id: int) -> Item:
    return _get_item(db, item_id)


def get_item_by_name(db: Session, name: str) -> Item | None:
    return db.query(Item).filter(Item.name == name).first()


def list_items(db: Session) -> list[Item]:
    return db.query(Item).order_by(Item.id.asc()).all()


def item_to_dict(item: Item) -> dict:
    return {
        "id": item.id,
        "name": item.name,
        "item_type": item.item_type,
        "base_price": item.base_price,
        "weight": item.weight,
        "is_equipment": item.is_equipment,
        "effects": _load(item.effects) or {},
        "description": item.description,
    }


# ---------------------------------------------------------------- inventory


def _find_inventory(
    db: Session, player_id: int, item_id: int
) -> PlayerInventory | None:
    return (
        db.query(PlayerInventory)
        .filter(
            PlayerInventory.player_id == player_id,
            PlayerInventory.item_id == item_id,
        )
        .first()
    )


def add_item(db: Session, player_id: int, item_id: int, count: int) -> PlayerInventory:
    if count <= 0:
        raise ValueError("count must be positive")
    _get_player(db, player_id)
    item = _get_item(db, item_id)

    row = _find_inventory(db, player_id, item_id)
    if row:
        row.quantity += count
    else:
        row = PlayerInventory(
            player_id=player_id,
            item_id=item.id,
            item_name=item.name,
            quantity=count,
            item_type=item.item_type,
        )
        db.add(row)
    db.commit()
    db.refresh(row)
    return row


def remove_item(db: Session, player_id: int, item_id: int, count: int) -> None:
    if count <= 0:
        raise ValueError("count must be positive")
    row = _find_inventory(db, player_id, item_id)
    if not row or row.quantity < count:
        raise ValueError("not enough items")
    row.quantity -= count
    if row.quantity <= 0:
        db.delete(row)
    db.commit()


def get_inventory(db: Session, player_id: int) -> list[dict]:
    _get_player(db, player_id)
    rows = (
        db.query(PlayerInventory)
        .filter(PlayerInventory.player_id == player_id)
        .order_by(PlayerInventory.id.asc())
        .all()
    )
    return [inventory_to_dict(r) for r in rows]


def inventory_to_dict(row: PlayerInventory) -> dict:
    return {
        "id": row.id,
        "player_id": row.player_id,
        "item_id": row.item_id,
        "item_name": row.item_name,
        "quantity": row.quantity,
        "item_type": row.item_type,
        "is_equipped": row.is_equipped,
    }


def equip_item(db: Session, player_id: int, inventory_id: int) -> PlayerInventory:
    row = (
        db.query(PlayerInventory)
        .filter(
            PlayerInventory.id == inventory_id,
            PlayerInventory.player_id == player_id,
        )
        .first()
    )
    if not row:
        raise ValueError("inventory item not found")
    item = _get_item(db, row.item_id) if row.item_id else None
    if not (item and item.is_equipment):
        raise ValueError("item is not equipment")
    row.is_equipped = 1
    db.commit()
    db.refresh(row)
    return row


def unequip_item(db: Session, player_id: int, inventory_id: int) -> PlayerInventory:
    row = (
        db.query(PlayerInventory)
        .filter(
            PlayerInventory.id == inventory_id,
            PlayerInventory.player_id == player_id,
        )
        .first()
    )
    if not row:
        raise ValueError("inventory item not found")
    row.is_equipped = 0
    db.commit()
    db.refresh(row)
    return row


def consume_item(db: Session, player_id: int, item_id: int) -> dict:
    profile = _get_player(db, player_id)
    item = _get_item(db, item_id)
    if item.item_type not in ("food", "consumable"):
        raise ValueError("item is not consumable")

    row = _find_inventory(db, player_id, item_id)
    if not row or row.quantity < 1:
        raise ValueError("not enough items")

    effects = _load(item.effects) or {}
    char = profile.character
    if char:
        if "hp" in effects:
            char.hp = min(char.max_hp, char.hp + int(effects["hp"]))
        if "stamina" in effects:
            char.stamina = min(char.max_stamina, char.stamina + int(effects["stamina"]))
        if "morale" in effects:
            char.morale = min(char.max_morale, char.morale + int(effects["morale"]))

    row.quantity -= 1
    if row.quantity <= 0:
        db.delete(row)
    db.commit()
    return {"item_id": item_id, "effects": effects}


# ---------------------------------------------------------------- market


def location_modifier(location_id: int) -> float:
    return 1.0


def day_factor(item_id: int, world_day: int) -> float:
    seed = (item_id * 1103515245 + world_day * 12345) % 1000
    return round(0.85 + (seed / 1000) * 0.30, 3)


def market_price(db: Session, item_id: int, location_id: int, world_day: int) -> int:
    item = _get_item(db, item_id)
    _get_location(db, location_id)
    raw = item.base_price * location_modifier(location_id) * day_factor(item_id, world_day)
    return max(1, int(raw))


def sell_price(db: Session, item_id: int, location_id: int, world_day: int) -> int:
    return max(1, int(market_price(db, item_id, location_id, world_day) * SELL_RATIO))


def buy(
    db: Session,
    player_id: int,
    item_id: int,
    location_id: int,
    count: int,
    world_day: int,
) -> dict:
    if count <= 0:
        raise ValueError("count must be positive")
    profile = _get_player(db, player_id)
    price = market_price(db, item_id, location_id, world_day)
    cost = price * count
    if profile.gold < cost:
        raise ValueError("not enough gold")

    profile.gold -= cost
    add_item(db, player_id, item_id, count)
    db.commit()
    return {"cost": cost, "price": price, "count": count, "gold": profile.gold}


def sell(
    db: Session,
    player_id: int,
    item_id: int,
    location_id: int,
    count: int,
    world_day: int,
) -> dict:
    if count <= 0:
        raise ValueError("count must be positive")
    profile = _get_player(db, player_id)
    row = _find_inventory(db, player_id, item_id)
    if not row or row.quantity < count:
        raise ValueError("not enough items")

    price = sell_price(db, item_id, location_id, world_day)
    revenue = price * count
    remove_item(db, player_id, item_id, count)
    profile.gold += revenue
    db.commit()
    return {"revenue": revenue, "price": price, "count": count, "gold": profile.gold}


# ---------------------------------------------------------------- property


def buy_property(
    db: Session, player_id: int, location_id: int, property_type: str, world_day: int
) -> Property:
    profile = _get_player(db, player_id)
    _get_location(db, location_id)
    if property_type not in PROPERTY_PRICES:
        raise ValueError(f"invalid property_type: {property_type}")
    price = PROPERTY_PRICES[property_type]
    if profile.gold < price:
        raise ValueError("not enough gold")

    profile.gold -= price
    prop = Property(
        player_id=player_id,
        location_id=location_id,
        property_type=property_type,
        purchase_price=price,
        created_day=world_day,
    )
    db.add(prop)
    db.commit()
    db.refresh(prop)
    return prop


def sell_property(db: Session, property_id: int, world_day: int) -> dict:
    prop = db.query(Property).filter(Property.id == property_id).first()
    if not prop:
        raise ValueError(f"Property {property_id} not found")
    profile = _get_player(db, prop.player_id)
    refund = int(prop.purchase_price * PROPERTY_REFUND_RATIO)
    profile.gold += refund
    db.delete(prop)
    db.commit()
    return {"refund": refund, "gold": profile.gold}


def get_properties(db: Session, player_id: int) -> list[dict]:
    _get_player(db, player_id)
    rows = (
        db.query(Property)
        .filter(Property.player_id == player_id)
        .order_by(Property.id.asc())
        .all()
    )
    return [property_to_dict(p) for p in rows]


def property_to_dict(prop: Property) -> dict:
    return {
        "id": prop.id,
        "player_id": prop.player_id,
        "location_id": prop.location_id,
        "property_type": prop.property_type,
        "purchase_price": prop.purchase_price,
        "created_day": prop.created_day,
    }


# ---------------------------------------------------------------- business


def buy_business(
    db: Session, player_id: int, location_id: int, business_type: str, world_day: int
) -> Business:
    profile = _get_player(db, player_id)
    _get_location(db, location_id)
    if business_type not in BUSINESS_PRICES:
        raise ValueError(f"invalid business_type: {business_type}")
    price = BUSINESS_PRICES[business_type]
    if profile.gold < price:
        raise ValueError("not enough gold")

    profile.gold -= price
    biz = Business(
        player_id=player_id,
        location_id=location_id,
        business_type=business_type,
        level=1,
        income_per_day=BUSINESS_INCOME[business_type],
        tax_rate=DEFAULT_TAX_RATE,
        created_day=world_day,
    )
    db.add(biz)
    db.commit()
    db.refresh(biz)
    return biz


def upgrade_business(db: Session, business_id: int, world_day: int) -> Business:
    biz = db.query(Business).filter(Business.id == business_id).first()
    if not biz:
        raise ValueError(f"Business {business_id} not found")
    profile = _get_player(db, biz.player_id)
    cost = BUSINESS_PRICES.get(biz.business_type, 300) * biz.level
    if profile.gold < cost:
        raise ValueError("not enough gold")

    profile.gold -= cost
    biz.level += 1
    biz.income_per_day += BUSINESS_INCOME.get(biz.business_type, 20)
    db.commit()
    db.refresh(biz)
    return biz


def sell_business(db: Session, business_id: int, world_day: int) -> dict:
    biz = db.query(Business).filter(Business.id == business_id).first()
    if not biz:
        raise ValueError(f"Business {business_id} not found")
    profile = _get_player(db, biz.player_id)
    base = BUSINESS_PRICES.get(biz.business_type, 300)
    refund = int(base * biz.level * BUSINESS_REFUND_RATIO)
    profile.gold += refund
    db.delete(biz)
    db.commit()
    return {"refund": refund, "gold": profile.gold}


def get_businesses(db: Session, player_id: int) -> list[dict]:
    _get_player(db, player_id)
    rows = (
        db.query(Business)
        .filter(Business.player_id == player_id)
        .order_by(Business.id.asc())
        .all()
    )
    return [business_to_dict(b) for b in rows]


def business_to_dict(biz: Business) -> dict:
    return {
        "id": biz.id,
        "player_id": biz.player_id,
        "location_id": biz.location_id,
        "business_type": biz.business_type,
        "level": biz.level,
        "income_per_day": biz.income_per_day,
        "tax_rate": biz.tax_rate,
        "created_day": biz.created_day,
    }


# ---------------------------------------------------------------- treasury


def get_treasury(db: Session, player_id: int) -> dict:
    _get_player(db, player_id)
    treasury = _get_treasury(db, player_id, create=True)
    db.commit()
    return {"player_id": player_id, "balance": treasury.balance}


def deposit(db: Session, player_id: int, amount: int) -> dict:
    if amount <= 0:
        raise ValueError("amount must be positive")
    profile = _get_player(db, player_id)
    if profile.gold < amount:
        raise ValueError("not enough gold")
    treasury = _get_treasury(db, player_id, create=True)
    profile.gold -= amount
    treasury.balance += amount
    db.commit()
    return {"gold": profile.gold, "balance": treasury.balance}


def withdraw(db: Session, player_id: int, amount: int) -> dict:
    if amount <= 0:
        raise ValueError("amount must be positive")
    profile = _get_player(db, player_id)
    treasury = _get_treasury(db, player_id, create=True)
    if treasury.balance < amount:
        raise ValueError("not enough treasury balance")
    treasury.balance -= amount
    profile.gold += amount
    db.commit()
    return {"gold": profile.gold, "balance": treasury.balance}


# ---------------------------------------------------------------- accrual


def accrue_economy(db: Session, player_id: int, current_day: int, commit: bool = True) -> dict:
    _get_player(db, player_id)
    treasury = _get_treasury(db, player_id, create=True)
    days = current_day - treasury.last_accrued_day
    if days <= 0:
        return {"days": 0, "gross": 0, "tax": 0, "net": 0, "balance": treasury.balance}

    gross = 0
    tax = 0
    businesses = db.query(Business).filter(Business.player_id == player_id).all()
    for biz in businesses:
        biz_gross = biz.income_per_day * days
        biz_tax = biz_gross * biz.tax_rate // 100
        gross += biz_gross
        tax += biz_tax
        treasury.balance += biz_gross - biz_tax

    treasury.last_accrued_day = current_day
    if commit:
        db.commit()
        db.refresh(treasury)
    return {
        "days": days,
        "gross": gross,
        "tax": tax,
        "net": gross - tax,
        "balance": treasury.balance,
    }