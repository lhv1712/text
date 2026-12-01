from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.api.schemas import PopulationResponse, SimulateRequest
from backend.database.connection import get_db
from backend.systems import simulator as simulator_engine

router = APIRouter(prefix="/simulation", tags=["simulation"])


@router.post("/day")
def simulate(req: SimulateRequest, db: Session = Depends(get_db)):
    return simulator_engine.simulate_day(db, req.day, req.seed)


@router.get("/status")
def status(db: Session = Depends(get_db)):
    return simulator_engine.get_status(db)


@router.get("/consistency")
def consistency(db: Session = Depends(get_db)):
    return {"issues": simulator_engine.check_consistency(db)}


@router.get("/populations", response_model=list[PopulationResponse])
def populations(db: Session = Depends(get_db)):
    return simulator_engine.list_populations(db)