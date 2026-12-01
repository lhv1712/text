from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.api.schemas import (
    FactionCreateRequest,
    FactionJoinRequest,
    FactionLeaderRequest,
    FactionParentRequest,
    FactionRelationRequest,
    FactionReputationRequest,
    FactionResponse,
    FactionTargetRequest,
    FactionTerritoryRequest,
)
from backend.database.connection import get_db
from backend.systems import faction as faction_engine

router = APIRouter(prefix="/factions", tags=["factions"])


def _fail(exc: ValueError):
    msg = str(exc)
    status = 404 if "not found" in msg else 400
    raise HTTPException(status_code=status, detail=msg)


@router.post("", response_model=FactionResponse, status_code=201)
def create(req: FactionCreateRequest, db: Session = Depends(get_db)):
    try:
        faction = faction_engine.create_faction(
            db, req.name, req.description, req.leader_id, req.parent_id
        )
    except ValueError as e:
        _fail(e)
    return faction_engine.faction_to_dict(faction)


@router.get("", response_model=list[FactionResponse])
def list_factions(db: Session = Depends(get_db)):
    return [faction_engine.faction_to_dict(f) for f in faction_engine.list_factions(db)]


@router.get("/relations")
def get_relation(a: int, b: int, db: Session = Depends(get_db)):
    try:
        return faction_engine.get_relation(db, a, b)
    except ValueError as e:
        _fail(e)


@router.post("/relations")
def set_relation(req: FactionRelationRequest, db: Session = Depends(get_db)):
    try:
        faction_engine.set_relation(
            db,
            req.faction_a_id,
            req.faction_b_id,
            req.relation_type,
            req.value,
            req.world_day,
        )
    except ValueError as e:
        _fail(e)
    return faction_engine.get_relation(db, req.faction_a_id, req.faction_b_id)


@router.get("/{faction_id}", response_model=FactionResponse)
def get(faction_id: int, db: Session = Depends(get_db)):
    try:
        faction = faction_engine.get_faction(db, faction_id)
    except ValueError as e:
        _fail(e)
    return faction_engine.faction_to_dict(faction)


@router.get("/{faction_id}/members")
def members(faction_id: int, db: Session = Depends(get_db)):
    try:
        chars = faction_engine.list_members(db, faction_id)
    except ValueError as e:
        _fail(e)
    return [{"id": c.id, "name": c.name, "character_type": c.character_type} for c in chars]


@router.get("/{faction_id}/territory")
def territory(faction_id: int, db: Session = Depends(get_db)):
    try:
        locs = faction_engine.get_territory(db, faction_id)
    except ValueError as e:
        _fail(e)
    return [
        {"id": l.id, "name": l.name, "location_type": l.location_type} for l in locs
    ]


@router.post("/{faction_id}/leader", response_model=FactionResponse)
def leader(faction_id: int, req: FactionLeaderRequest, db: Session = Depends(get_db)):
    try:
        faction = faction_engine.transfer_leadership(db, faction_id, req.character_id)
    except ValueError as e:
        _fail(e)
    return faction_engine.faction_to_dict(faction)


@router.post("/{faction_id}/parent", response_model=FactionResponse)
def parent(faction_id: int, req: FactionParentRequest, db: Session = Depends(get_db)):
    try:
        faction = faction_engine.set_parent(db, faction_id, req.parent_id)
    except ValueError as e:
        _fail(e)
    return faction_engine.faction_to_dict(faction)


@router.post("/{faction_id}/territory")
def assign_territory(
    faction_id: int, req: FactionTerritoryRequest, day: int = 1, db: Session = Depends(get_db)
):
    try:
        loc = faction_engine.assign_territory(db, faction_id, req.location_id, day)
    except ValueError as e:
        _fail(e)
    return {"id": loc.id, "name": loc.name, "owner_faction_id": loc.owner_faction_id}


@router.post("/{faction_id}/war")
def war(faction_id: int, req: FactionTargetRequest, day: int = 1, db: Session = Depends(get_db)):
    try:
        return faction_engine.declare_war(db, faction_id, req.target_id, day)
    except ValueError as e:
        _fail(e)


@router.post("/{faction_id}/peace")
def peace(faction_id: int, req: FactionTargetRequest, day: int = 1, db: Session = Depends(get_db)):
    try:
        return faction_engine.make_peace(db, faction_id, req.target_id, day)
    except ValueError as e:
        _fail(e)


@router.post("/{faction_id}/alliance")
def alliance(faction_id: int, req: FactionTargetRequest, day: int = 1, db: Session = Depends(get_db)):
    try:
        return faction_engine.propose_alliance(db, faction_id, req.target_id, day)
    except ValueError as e:
        _fail(e)


@router.post("/{faction_id}/break-alliance")
def break_alliance(faction_id: int, req: FactionTargetRequest, day: int = 1, db: Session = Depends(get_db)):
    try:
        return faction_engine.break_alliance(db, faction_id, req.target_id, day)
    except ValueError as e:
        _fail(e)


@router.get("/{faction_id}/reputation/{player_id}")
def get_reputation(faction_id: int, player_id: int, db: Session = Depends(get_db)):
    try:
        value = faction_engine.get_player_reputation(db, player_id, faction_id)
    except ValueError as e:
        _fail(e)
    return faction_engine.reputation_to_dict(player_id, faction_id, value)


@router.post("/{faction_id}/reputation/{player_id}")
def adjust_reputation(
    faction_id: int, player_id: int, req: FactionReputationRequest, db: Session = Depends(get_db)
):
    try:
        value = faction_engine.adjust_player_reputation(db, player_id, faction_id, req.delta)
    except ValueError as e:
        _fail(e)
    return faction_engine.reputation_to_dict(player_id, faction_id, value)


@router.post("/{faction_id}/join")
def join(faction_id: int, req: FactionJoinRequest, day: int = 1, db: Session = Depends(get_db)):
    try:
        char = faction_engine.join_faction(db, req.character_id, faction_id, day)
    except ValueError as e:
        _fail(e)
    return {"id": char.id, "name": char.name, "faction_id": char.faction_id}


@router.post("/{faction_id}/leave")
def leave(faction_id: int, req: FactionJoinRequest, day: int = 1, db: Session = Depends(get_db)):
    try:
        char = faction_engine.leave_faction(db, req.character_id, day)
    except ValueError as e:
        _fail(e)
    return {"id": char.id, "name": char.name, "faction_id": char.faction_id}