from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.ai.quests import generate_quest_draft
from backend.api.schemas import (
    QuestAcceptRequest,
    QuestCreateRequest,
    QuestFailRequest,
    QuestGenerateRequest,
    QuestInstanceResponse,
    QuestProgressRequest,
    QuestResponse,
)
from backend.database.connection import get_db
from backend.database.models import PlayerProfile
from backend.quests import engine as quest_engine

router = APIRouter(prefix="/quests", tags=["quests"])


def _world_day(db: Session, player_id: int) -> int:
    profile = db.query(PlayerProfile).filter(PlayerProfile.id == player_id).first()
    if not profile:
        raise HTTPException(status_code=404, detail=f"Player {player_id} not found")
    return profile.world_day


def _fail(exc: ValueError):
    msg = str(exc)
    status = 404 if "not found" in msg else 400
    raise HTTPException(status_code=status, detail=msg)


@router.post("", response_model=QuestResponse, status_code=201)
def create_quest(req: QuestCreateRequest, db: Session = Depends(get_db)):
    objectives = [o.model_dump() for o in req.objectives]
    try:
        quest = quest_engine.create_quest(
            db,
            req.name,
            req.description,
            req.quest_type,
            objectives,
            req.prerequisites,
            req.rewards,
            req.failure_conditions,
            req.branches,
            req.time_window,
        )
    except ValueError as e:
        _fail(e)
    return quest_engine.quest_to_dict(quest)


@router.get("", response_model=list[QuestResponse])
def list_quests(
    quest_type: str | None = None,
    active_only: bool = True,
    db: Session = Depends(get_db),
):
    return [quest_engine.quest_to_dict(q) for q in quest_engine.list_quests(db, quest_type, active_only)]


@router.get("/available", response_model=list[QuestResponse])
def available(player_id: int, db: Session = Depends(get_db)):
    day = _world_day(db, player_id)
    return quest_engine.list_available(db, player_id, day)


@router.post("/generate")
def generate(req: QuestGenerateRequest, db: Session = Depends(get_db)):
    try:
        return generate_quest_draft(db, req.player_id, req.quest_type)
    except ValueError as e:
        _fail(e)


@router.get("/instances", response_model=list[QuestInstanceResponse])
def list_instances(
    player_id: int, status: str | None = None, db: Session = Depends(get_db)
):
    return [
        quest_engine.instance_to_dict(i)
        for i in quest_engine.list_instances(db, player_id, status)
    ]


@router.get("/instances/{instance_id}", response_model=QuestInstanceResponse)
def get_instance(instance_id: int, db: Session = Depends(get_db)):
    try:
        instance = quest_engine.get_instance(db, instance_id)
    except ValueError as e:
        _fail(e)
    return quest_engine.instance_to_dict(instance)


@router.post("/{quest_id}/accept", response_model=QuestInstanceResponse, status_code=201)
def accept(quest_id: int, req: QuestAcceptRequest, db: Session = Depends(get_db)):
    day = _world_day(db, req.player_id)
    try:
        instance = quest_engine.accept_quest(db, req.player_id, quest_id, day)
    except ValueError as e:
        _fail(e)
    return quest_engine.instance_to_dict(instance)


@router.post("/instances/{instance_id}/objectives/{objective_id}/progress")
def progress(
    instance_id: int,
    objective_id: int,
    req: QuestProgressRequest,
    db: Session = Depends(get_db),
):
    instance = quest_engine.get_instance(db, instance_id)
    day = _world_day(db, instance.player_id)
    try:
        objective = quest_engine.progress_objective(
            db, instance_id, objective_id, req.delta, day
        )
    except ValueError as e:
        _fail(e)
    return quest_engine.objective_to_dict(objective)


@router.post("/instances/{instance_id}/complete", response_model=QuestInstanceResponse)
def complete(instance_id: int, db: Session = Depends(get_db)):
    instance = quest_engine.get_instance(db, instance_id)
    day = _world_day(db, instance.player_id)
    try:
        return quest_engine.complete_quest(db, instance_id, day)
    except ValueError as e:
        _fail(e)


@router.post("/instances/{instance_id}/fail", response_model=QuestInstanceResponse)
def fail(instance_id: int, req: QuestFailRequest, db: Session = Depends(get_db)):
    instance = quest_engine.get_instance(db, instance_id)
    day = _world_day(db, instance.player_id)
    try:
        result = quest_engine.fail_quest(db, instance_id, req.reason, day)
    except ValueError as e:
        _fail(e)
    return quest_engine.instance_to_dict(result)


@router.post("/instances/{instance_id}/abandon", response_model=QuestInstanceResponse)
def abandon(instance_id: int, db: Session = Depends(get_db)):
    instance = quest_engine.get_instance(db, instance_id)
    day = _world_day(db, instance.player_id)
    try:
        result = quest_engine.abandon_quest(db, instance_id, day)
    except ValueError as e:
        _fail(e)
    return quest_engine.instance_to_dict(result)