from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.ai.dialogue import generate_dialogue
from backend.api.schemas import (
    AttitudeAdjustRequest,
    NpcDialogueRequest,
    NpcDialogueResponse,
    NpcGoalCreateRequest,
    NpcGoalResponse,
    NpcMemoryResponse,
    NpcProfileCreateRequest,
    NpcProfileResponse,
    NpcScheduleCreateRequest,
    NpcScheduleResponse,
)
from backend.database.connection import get_db
from backend.engine import npc as npc_engine

router = APIRouter(prefix="/npc", tags=["npc"])


def _fail(exc: ValueError, not_found: bool = False):
    raise HTTPException(status_code=404 if not_found else 400, detail=str(exc))


@router.post("/{npc_id}/profile", response_model=NpcProfileResponse)
def upsert_profile(
    npc_id: int, req: NpcProfileCreateRequest, db: Session = Depends(get_db)
):
    try:
        profile = npc_engine.upsert_npc_profile(db, npc_id, req.personality, req.summary)
    except ValueError as e:
        _fail(e, not_found="not found" in str(e))
    return npc_engine.profile_to_dict(profile)


@router.get("/{npc_id}/profile")
def get_profile(npc_id: int, db: Session = Depends(get_db)):
    profile = npc_engine.get_npc_profile(db, npc_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    goals = npc_engine.list_goals(db, npc_id)
    return {
        **npc_engine.profile_to_dict(profile),
        "goals": [npc_engine.goal_to_dict(g) for g in goals],
    }


@router.post("/{npc_id}/goals", response_model=NpcGoalResponse, status_code=201)
def add_goal(npc_id: int, req: NpcGoalCreateRequest, db: Session = Depends(get_db)):
    try:
        goal = npc_engine.add_goal(
            db, npc_id, req.goal_text, req.goal_type, req.priority, req.world_day
        )
    except ValueError as e:
        _fail(e, not_found="not found" in str(e))
    return npc_engine.goal_to_dict(goal)


@router.post("/{npc_id}/goals/{goal_id}/complete", response_model=NpcGoalResponse)
def complete_goal(npc_id: int, goal_id: int, db: Session = Depends(get_db)):
    try:
        goal = npc_engine.complete_goal(db, goal_id)
    except ValueError as e:
        _fail(e, not_found="not found" in str(e))
    return npc_engine.goal_to_dict(goal)


@router.post("/{npc_id}/schedule", response_model=NpcScheduleResponse, status_code=201)
def add_schedule(
    npc_id: int, req: NpcScheduleCreateRequest, db: Session = Depends(get_db)
):
    try:
        schedule = npc_engine.add_schedule(
            db,
            npc_id,
            req.location_id,
            req.start_hour,
            req.end_hour,
            req.activity,
            req.day_of_week,
        )
    except ValueError as e:
        _fail(e, not_found="not found" in str(e))
    return npc_engine.schedule_to_dict(schedule)


@router.get("/{npc_id}/schedule", response_model=list[NpcScheduleResponse])
def get_schedule(
    npc_id: int,
    hour: int | None = None,
    day_of_week: int | None = None,
    db: Session = Depends(get_db),
):
    if hour is not None:
        schedule = npc_engine.get_schedule_for_hour(db, npc_id, hour, day_of_week)
        return [npc_engine.schedule_to_dict(schedule)] if schedule else []
    return [npc_engine.schedule_to_dict(s) for s in npc_engine.list_schedules(db, npc_id)]


@router.get("/{npc_id}/memories", response_model=list[NpcMemoryResponse])
def get_memories(
    npc_id: int, day: int = 1, limit: int = 8, db: Session = Depends(get_db)
):
    memories = npc_engine.retrieve_memories(db, npc_id, day, limit)
    return [npc_engine.memory_to_dict(m) for m in memories]


@router.post("/{npc_id}/dialogue", response_model=NpcDialogueResponse)
def dialogue(npc_id: int, req: NpcDialogueRequest, db: Session = Depends(get_db)):
    try:
        result = generate_dialogue(db, npc_id, req.player_id, req.message, req.max_tokens)
    except ValueError as e:
        _fail(e, not_found="not found" in str(e))
    return result


@router.get("/{npc_id}/attitude/{other_id}")
def get_attitude(npc_id: int, other_id: int, db: Session = Depends(get_db)):
    return {"npc_id": npc_id, "other_id": other_id, "attitude": npc_engine.get_attitude(db, npc_id, other_id)}


@router.post("/{npc_id}/attitude/{other_id}")
def adjust_attitude(
    npc_id: int, other_id: int, req: AttitudeAdjustRequest, db: Session = Depends(get_db)
):
    value = npc_engine.adjust_attitude(db, npc_id, other_id, req.delta)
    return {"npc_id": npc_id, "other_id": other_id, "attitude": value}


@router.post("/{npc_id}/act")
def act(npc_id: int, day: int, hour: int, db: Session = Depends(get_db)):
    try:
        return npc_engine.decide_npc_action(db, npc_id, day, hour)
    except ValueError as e:
        _fail(e, not_found="not found" in str(e))