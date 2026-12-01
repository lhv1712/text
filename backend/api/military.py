from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.api.schemas import (
    ArmyCreateRequest,
    ArmyResponse,
    ArmyTroopsRequest,
    BattleRequest,
    BattleResponse,
    CampaignCreateRequest,
    CampaignResponse,
    CombatRequest,
    CommanderRequest,
    SiegeRequest,
    TroopTypeCreateRequest,
    TroopTypeResponse,
)
from backend.database.connection import get_db
from backend.systems import military as military_engine

router = APIRouter(prefix="/military", tags=["military"])


def _fail(exc: ValueError):
    msg = str(exc)
    status = 404 if "not found" in msg else 400
    raise HTTPException(status_code=status, detail=msg)


# ---------------------------------------------------------------- troop types


@router.post("/troop-types", response_model=TroopTypeResponse, status_code=201)
def create_troop_type(req: TroopTypeCreateRequest, db: Session = Depends(get_db)):
    try:
        tt = military_engine.create_troop_type(
            db,
            req.name,
            req.attack,
            req.defense,
            req.speed,
            req.cost,
            req.counter_vs,
            req.description,
        )
    except ValueError as e:
        _fail(e)
    return military_engine.troop_type_to_dict(tt)


@router.get("/troop-types", response_model=list[TroopTypeResponse])
def list_troop_types(db: Session = Depends(get_db)):
    return [military_engine.troop_type_to_dict(t) for t in military_engine.list_troop_types(db)]


# ---------------------------------------------------------------- armies


@router.post("/armies", response_model=ArmyResponse, status_code=201)
def create_army(req: ArmyCreateRequest, db: Session = Depends(get_db)):
    try:
        army = military_engine.create_army(
            db,
            req.faction_id,
            req.location_id,
            req.commander_id,
            req.composition,
            req.day,
        )
    except ValueError as e:
        _fail(e)
    return military_engine.army_to_dict(army)


@router.get("/armies", response_model=list[ArmyResponse])
def list_armies(faction_id: int | None = None, db: Session = Depends(get_db)):
    return [military_engine.army_to_dict(a) for a in military_engine.list_armies(db, faction_id)]


@router.get("/armies/{army_id}", response_model=ArmyResponse)
def get_army(army_id: int, db: Session = Depends(get_db)):
    try:
        army = military_engine.get_army(db, army_id)
    except ValueError as e:
        _fail(e)
    return military_engine.army_to_dict(army)


@router.post("/armies/{army_id}/troops", response_model=ArmyResponse)
def add_troops(army_id: int, req: ArmyTroopsRequest, db: Session = Depends(get_db)):
    try:
        army = military_engine.add_troops(db, army_id, req.troop_type, req.count)
    except ValueError as e:
        _fail(e)
    return military_engine.army_to_dict(army)


@router.post("/armies/{army_id}/commander", response_model=ArmyResponse)
def assign_commander(army_id: int, req: CommanderRequest, db: Session = Depends(get_db)):
    try:
        army = military_engine.assign_commander(db, army_id, req.character_id)
    except ValueError as e:
        _fail(e)
    return military_engine.army_to_dict(army)


# ---------------------------------------------------------------- combat


@router.post("/combat")
def combat(req: CombatRequest, db: Session = Depends(get_db)):
    try:
        return military_engine.resolve_combat(db, req.attacker_id, req.defender_id, req.seed)
    except ValueError as e:
        _fail(e)


@router.post("/battles", response_model=BattleResponse, status_code=201)
def battle(req: BattleRequest, db: Session = Depends(get_db)):
    try:
        result = military_engine.resolve_battle(
            db, req.attacker_army_id, req.defender_army_id, req.day, req.campaign_id
        )
    except ValueError as e:
        _fail(e)
    return result


@router.post("/sieges", status_code=201)
def siege(req: SiegeRequest, db: Session = Depends(get_db)):
    try:
        return military_engine.resolve_siege(
            db, req.army_id, req.location_id, req.day, req.campaign_id
        )
    except ValueError as e:
        _fail(e)


# ---------------------------------------------------------------- campaigns


@router.post("/campaigns", response_model=CampaignResponse, status_code=201)
def create_campaign(req: CampaignCreateRequest, db: Session = Depends(get_db)):
    try:
        camp = military_engine.create_campaign(db, req.faction_id, req.name, req.day)
    except ValueError as e:
        _fail(e)
    return military_engine.campaign_to_dict(camp)


@router.get("/campaigns", response_model=list[CampaignResponse])
def list_campaigns(faction_id: int | None = None, db: Session = Depends(get_db)):
    return [military_engine.campaign_to_dict(c) for c in military_engine.list_campaigns(db, faction_id)]


@router.get("/campaigns/{campaign_id}")
def get_campaign(campaign_id: int, db: Session = Depends(get_db)):
    try:
        return military_engine.get_campaign(db, campaign_id)
    except ValueError as e:
        _fail(e)


@router.post("/campaigns/{campaign_id}/end", response_model=CampaignResponse)
def end_campaign(campaign_id: int, db: Session = Depends(get_db)):
    try:
        camp = military_engine.end_campaign(db, campaign_id)
    except ValueError as e:
        _fail(e)
    return military_engine.campaign_to_dict(camp)


@router.get("/battles", response_model=list[BattleResponse])
def list_battles(campaign_id: int | None = None, db: Session = Depends(get_db)):
    query = military_engine.Battle
    q = db.query(query)
    if campaign_id is not None:
        q = q.filter(query.campaign_id == campaign_id)
    return [military_engine.battle_to_dict(b) for b in q.order_by(query.id.desc()).all()]