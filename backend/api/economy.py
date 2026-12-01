from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.api.schemas import (
    BusinessBuyRequest,
    BusinessResponse,
    InventoryAddRequest,
    InventoryResponse,
    ItemCreateRequest,
    ItemResponse,
    PropertyBuyRequest,
    PropertyResponse,
    TradeRequest,
    TreasuryRequest,
)
from backend.database.connection import get_db
from backend.database.models import PlayerInventory
from backend.systems import economy as economy_engine

router = APIRouter(prefix="/economy", tags=["economy"])


def _fail(exc: ValueError):
    msg = str(exc)
    status = 404 if "not found" in msg else 400
    raise HTTPException(status_code=status, detail=msg)


# ---------------------------------------------------------------- items


@router.post("/items", response_model=ItemResponse, status_code=201)
def create_item(req: ItemCreateRequest, db: Session = Depends(get_db)):
    try:
        item = economy_engine.create_item(
            db,
            req.name,
            req.item_type,
            req.base_price,
            req.weight,
            req.is_equipment,
            req.effects,
            req.description,
        )
    except ValueError as e:
        _fail(e)
    return economy_engine.item_to_dict(item)


@router.get("/items", response_model=list[ItemResponse])
def list_items(db: Session = Depends(get_db)):
    return [economy_engine.item_to_dict(i) for i in economy_engine.list_items(db)]


# ---------------------------------------------------------------- inventory


@router.get("/inventory", response_model=list[InventoryResponse])
def inventory(player_id: int, db: Session = Depends(get_db)):
    try:
        return economy_engine.get_inventory(db, player_id)
    except ValueError as e:
        _fail(e)


@router.post("/inventory", response_model=InventoryResponse, status_code=201)
def add_inventory(req: InventoryAddRequest, db: Session = Depends(get_db)):
    try:
        row = economy_engine.add_item(db, req.player_id, req.item_id, req.count)
    except ValueError as e:
        _fail(e)
    return economy_engine.inventory_to_dict(row)


@router.post("/inventory/{inventory_id}/equip", response_model=InventoryResponse)
def equip(inventory_id: int, player_id: int, db: Session = Depends(get_db)):
    try:
        row = economy_engine.equip_item(db, player_id, inventory_id)
    except ValueError as e:
        _fail(e)
    return economy_engine.inventory_to_dict(row)


@router.post("/inventory/{inventory_id}/unequip", response_model=InventoryResponse)
def unequip(inventory_id: int, player_id: int, db: Session = Depends(get_db)):
    try:
        row = economy_engine.unequip_item(db, player_id, inventory_id)
    except ValueError as e:
        _fail(e)
    return economy_engine.inventory_to_dict(row)


@router.post("/inventory/{inventory_id}/consume")
def consume(inventory_id: int, player_id: int, db: Session = Depends(get_db)):
    row = (
        db.query(PlayerInventory)
        .filter(
            PlayerInventory.id == inventory_id,
            PlayerInventory.player_id == player_id,
        )
        .first()
    )
    if not row or row.item_id is None:
        raise HTTPException(status_code=404, detail="inventory item not found")
    try:
        return economy_engine.consume_item(db, player_id, row.item_id)
    except ValueError as e:
        _fail(e)


# ---------------------------------------------------------------- market


@router.get("/market")
def market(item_id: int, location_id: int, day: int = 1, db: Session = Depends(get_db)):
    try:
        buy = economy_engine.market_price(db, item_id, location_id, day)
        sell = economy_engine.sell_price(db, item_id, location_id, day)
    except ValueError as e:
        _fail(e)
    return {"item_id": item_id, "location_id": location_id, "buy": buy, "sell": sell}


@router.post("/buy")
def buy(req: TradeRequest, db: Session = Depends(get_db)):
    try:
        return economy_engine.buy(
            db, req.player_id, req.item_id, req.location_id, req.count, req.day
        )
    except ValueError as e:
        _fail(e)


@router.post("/sell")
def sell(req: TradeRequest, db: Session = Depends(get_db)):
    try:
        return economy_engine.sell(
            db, req.player_id, req.item_id, req.location_id, req.count, req.day
        )
    except ValueError as e:
        _fail(e)


# ---------------------------------------------------------------- property


@router.post("/properties", response_model=PropertyResponse, status_code=201)
def buy_property(req: PropertyBuyRequest, db: Session = Depends(get_db)):
    try:
        prop = economy_engine.buy_property(
            db, req.player_id, req.location_id, req.property_type, req.day
        )
    except ValueError as e:
        _fail(e)
    return economy_engine.property_to_dict(prop)


@router.get("/properties", response_model=list[PropertyResponse])
def properties(player_id: int, db: Session = Depends(get_db)):
    try:
        return economy_engine.get_properties(db, player_id)
    except ValueError as e:
        _fail(e)


@router.post("/properties/{property_id}/sell")
def sell_property(property_id: int, day: int = 1, db: Session = Depends(get_db)):
    try:
        return economy_engine.sell_property(db, property_id, day)
    except ValueError as e:
        _fail(e)


# ---------------------------------------------------------------- business


@router.post("/businesses", response_model=BusinessResponse, status_code=201)
def buy_business(req: BusinessBuyRequest, db: Session = Depends(get_db)):
    try:
        biz = economy_engine.buy_business(
            db, req.player_id, req.location_id, req.business_type, req.day
        )
    except ValueError as e:
        _fail(e)
    return economy_engine.business_to_dict(biz)


@router.get("/businesses", response_model=list[BusinessResponse])
def businesses(player_id: int, db: Session = Depends(get_db)):
    try:
        return economy_engine.get_businesses(db, player_id)
    except ValueError as e:
        _fail(e)


@router.post("/businesses/{business_id}/upgrade", response_model=BusinessResponse)
def upgrade_business(business_id: int, day: int = 1, db: Session = Depends(get_db)):
    try:
        biz = economy_engine.upgrade_business(db, business_id, day)
    except ValueError as e:
        _fail(e)
    return economy_engine.business_to_dict(biz)


@router.post("/businesses/{business_id}/sell")
def sell_business(business_id: int, day: int = 1, db: Session = Depends(get_db)):
    try:
        return economy_engine.sell_business(db, business_id, day)
    except ValueError as e:
        _fail(e)


# ---------------------------------------------------------------- treasury


@router.get("/treasury")
def treasury(player_id: int, db: Session = Depends(get_db)):
    try:
        return economy_engine.get_treasury(db, player_id)
    except ValueError as e:
        _fail(e)


@router.post("/treasury/deposit")
def deposit(req: TreasuryRequest, db: Session = Depends(get_db)):
    try:
        return economy_engine.deposit(db, req.player_id, req.amount)
    except ValueError as e:
        _fail(e)


@router.post("/treasury/withdraw")
def withdraw(req: TreasuryRequest, db: Session = Depends(get_db)):
    try:
        return economy_engine.withdraw(db, req.player_id, req.amount)
    except ValueError as e:
        _fail(e)


@router.post("/accrue")
def accrue(player_id: int, day: int = 1, db: Session = Depends(get_db)):
    try:
        return economy_engine.accrue_economy(db, player_id, day)
    except ValueError as e:
        _fail(e)