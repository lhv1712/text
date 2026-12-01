import uuid

import pytest
from fastapi.testclient import TestClient

from backend.database.connection import SessionLocal
from backend.database.models import (
    Character,
    Location,
    PlayerProfile,
    WorldRegion,
)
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
    return char_id, profile.id, profile


def _make_location(db):
    unique = uuid.uuid4().hex[:6]
    region = WorldRegion(name=f"R {unique}")
    db.add(region)
    db.flush()
    loc = Location(
        name=f"City {unique}", region_id=region.id, location_type="city", x=0, y=0
    )
    db.add(loc)
    db.commit()
    db.refresh(loc)
    return loc.id


def _create_item(**overrides):
    payload = {
        "name": f"Item {uuid.uuid4().hex[:8]}",
        "item_type": "misc",
        "base_price": 10,
    }
    payload.update(overrides)
    return client.post("/economy/items", json=payload)


# ---------------------------------------------------------------- items


def test_item_create_and_validate(db):
    resp = _create_item(item_type="weapon", base_price=100, is_equipment=True)
    assert resp.status_code == 201
    assert resp.json()["is_equipment"] == 1

    dup = client.post(
        "/economy/items",
        json={"name": resp.json()["name"], "item_type": "misc", "base_price": 1},
    )
    assert dup.status_code == 400

    bad = _create_item(item_type="nonsense")
    assert bad.status_code == 400


def test_add_unregistered_item_rejected(db):
    _, player_id, _ = _make_player(db, "NoItemHero")
    resp = client.post(
        "/economy/inventory", json={"player_id": player_id, "item_id": 99999, "count": 1}
    )
    assert resp.status_code == 404


# ---------------------------------------------------------------- trade


def test_buy_and_sell(db):
    _, player_id, profile = _make_player(db, "TraderHero")
    loc_id = _make_location(db)
    item_id = _create_item(base_price=5).json()["id"]

    # insufficient gold
    profile.gold = 0
    db.commit()
    poor = client.post(
        "/economy/buy",
        json={"player_id": player_id, "item_id": item_id, "location_id": loc_id, "count": 1, "day": 1},
    )
    assert poor.status_code == 400

    profile.gold = 1000
    db.commit()

    bought = client.post(
        "/economy/buy",
        json={"player_id": player_id, "item_id": item_id, "location_id": loc_id, "count": 2, "day": 1},
    )
    assert bought.status_code == 200
    assert bought.json()["count"] == 2

    inv = client.get("/economy/inventory", params={"player_id": player_id}).json()
    assert any(r["item_id"] == item_id and r["quantity"] == 2 for r in inv)

    # sell more than owned rejected
    oversell = client.post(
        "/economy/sell",
        json={"player_id": player_id, "item_id": item_id, "location_id": loc_id, "count": 5, "day": 1},
    )
    assert oversell.status_code == 400

    sold = client.post(
        "/economy/sell",
        json={"player_id": player_id, "item_id": item_id, "location_id": loc_id, "count": 1, "day": 1},
    )
    assert sold.status_code == 200
    inv = client.get("/economy/inventory", params={"player_id": player_id}).json()
    assert any(r["item_id"] == item_id and r["quantity"] == 1 for r in inv)
    db.rollback()


def test_market_deterministic(db):
    loc_id = _make_location(db)
    item_id = _create_item(base_price=100).json()["id"]

    m1 = client.get(
        "/economy/market", params={"item_id": item_id, "location_id": loc_id, "day": 1}
    ).json()
    m2 = client.get(
        "/economy/market", params={"item_id": item_id, "location_id": loc_id, "day": 1}
    ).json()
    assert m1["buy"] == m2["buy"]
    assert m1["sell"] < m1["buy"]
    assert m1["buy"] > 0


# ---------------------------------------------------------------- equipment + consume


def test_equip_and_consume(db):
    char_id, player_id, profile = _make_player(db, "GearHero")
    loc_id = _make_location(db)
    weapon_id = _create_item(item_type="weapon", base_price=50, is_equipment=True).json()["id"]
    food_id = _create_item(
        item_type="food", base_price=5, effects={"stamina": 30}
    ).json()["id"]

    client.post("/economy/inventory", json={"player_id": player_id, "item_id": weapon_id})
    client.post("/economy/inventory", json={"player_id": player_id, "item_id": food_id})

    inv = client.get("/economy/inventory", params={"player_id": player_id}).json()
    weapon_row = next(r for r in inv if r["item_id"] == weapon_id)
    food_row = next(r for r in inv if r["item_id"] == food_id)

    equipped = client.post(
        "/economy/inventory/{}/equip".format(weapon_row["id"]),
        params={"player_id": player_id},
    )
    assert equipped.status_code == 200
    assert equipped.json()["is_equipped"] == 1

    char = db.query(Character).filter(Character.id == char_id).first()
    char.stamina = 40
    db.commit()

    consumed = client.post(
        "/economy/inventory/{}/consume".format(food_row["id"]),
        params={"player_id": player_id},
    )
    assert consumed.status_code == 200
    db.expire_all()
    char = db.query(Character).filter(Character.id == char_id).first()
    assert char.stamina == 70
    db.rollback()


def test_non_equipment_equip_rejected(db):
    _, player_id, _ = _make_player(db, "NoEquipHero")
    item_id = _create_item(item_type="misc").json()["id"]
    client.post("/economy/inventory", json={"player_id": player_id, "item_id": item_id})
    inv = client.get("/economy/inventory", params={"player_id": player_id}).json()
    row = inv[0]
    resp = client.post(
        "/economy/inventory/{}/equip".format(row["id"]), params={"player_id": player_id}
    )
    assert resp.status_code == 400


# ---------------------------------------------------------------- property + business


def test_property_buy_sell(db):
    _, player_id, profile = _make_player(db, "LandHero")
    loc_id = _make_location(db)
    profile.gold = 5000
    db.commit()

    bought = client.post(
        "/economy/properties",
        json={"player_id": player_id, "location_id": loc_id, "property_type": "house", "day": 1},
    )
    assert bought.status_code == 201
    prop_id = bought.json()["id"]
    assert bought.json()["purchase_price"] == 500

    sold = client.post("/economy/properties/{}/sell".format(prop_id), params={"day": 2})
    assert sold.status_code == 200
    assert sold.json()["refund"] == 250
    db.rollback()


def test_business_upgrade_sell(db):
    _, player_id, profile = _make_player(db, "BizHero")
    loc_id = _make_location(db)
    profile.gold = 5000
    db.commit()

    bought = client.post(
        "/economy/businesses",
        json={"player_id": player_id, "location_id": loc_id, "business_type": "shop", "day": 1},
    )
    assert bought.status_code == 201
    biz_id = bought.json()["id"]
    assert bought.json()["income_per_day"] == 30

    upgraded = client.post(
        "/economy/businesses/{}/upgrade".format(biz_id), params={"day": 1}
    )
    assert upgraded.status_code == 200
    assert upgraded.json()["level"] == 2
    assert upgraded.json()["income_per_day"] == 60

    sold = client.post("/economy/businesses/{}/sell".format(biz_id), params={"day": 3})
    assert sold.status_code == 200
    db.rollback()


# ---------------------------------------------------------------- treasury + accrual


def test_treasury_deposit_withdraw(db):
    _, player_id, profile = _make_player(db, "BankHero")
    profile.gold = 1000
    db.commit()

    dep = client.post(
        "/economy/treasury/deposit", json={"player_id": player_id, "amount": 400}
    )
    assert dep.status_code == 200
    assert dep.json()["gold"] == 600
    assert dep.json()["balance"] == 400

    over = client.post(
        "/economy/treasury/withdraw", json={"player_id": player_id, "amount": 999}
    )
    assert over.status_code == 400

    wd = client.post(
        "/economy/treasury/withdraw", json={"player_id": player_id, "amount": 100}
    )
    assert wd.status_code == 200
    assert wd.json()["gold"] == 700
    assert wd.json()["balance"] == 300
    db.rollback()


def test_accrue_idempotent_with_tax(db):
    _, player_id, profile = _make_player(db, "IncomeHero")
    loc_id = _make_location(db)
    profile.gold = 5000
    db.commit()
    client.post(
        "/economy/businesses",
        json={"player_id": player_id, "location_id": loc_id, "business_type": "shop", "day": 1},
    )

    first = client.post("/economy/accrue", params={"player_id": player_id, "day": 5}).json()
    assert first["days"] == 5
    assert first["gross"] == 150
    assert first["tax"] == 15
    assert first["net"] == 135
    assert first["balance"] == 135

    again = client.post("/economy/accrue", params={"player_id": player_id, "day": 5}).json()
    assert again["days"] == 0
    assert again["balance"] == 135

    third = client.post("/economy/accrue", params={"player_id": player_id, "day": 6}).json()
    assert third["days"] == 1
    assert third["net"] == 27
    assert third["balance"] == 162
    db.rollback()