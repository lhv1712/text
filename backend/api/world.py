from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.api.schemas import (
    LocationInfo,
    MapData,
    RoadInfo,
    TravelRequest,
    TravelResponse,
)
from backend.database.connection import get_db
from backend.database.models import (
    Location,
    PlayerProfile,
    Road,
    TimelineEvent,
    WorldRegion,
)
from backend.world.discovery import discover, get_discoveries
from backend.world.travel import travel

router = APIRouter(prefix="/world", tags=["world"])


@router.get("/regions")
def list_regions(db: Session = Depends(get_db)):
    regions = db.query(WorldRegion).all()
    return [
        {"id": r.id, "name": r.name, "parent_id": r.parent_id, "description": r.description}
        for r in regions
    ]


@router.get("/locations", response_model=list[LocationInfo])
def list_locations(region_id: int | None = None, db: Session = Depends(get_db)):
    query = db.query(Location)
    if region_id is not None:
        query = query.filter(Location.region_id == region_id)
    return query.all()


@router.get("/locations/{location_id}", response_model=LocationInfo)
def get_location(location_id: int, db: Session = Depends(get_db)):
    loc = db.query(Location).filter(Location.id == location_id).first()
    if not loc:
        raise HTTPException(status_code=404, detail="Location not found")
    return loc


@router.get("/map", response_model=MapData)
def get_map(db: Session = Depends(get_db)):
    regions = db.query(WorldRegion).all()
    locations = db.query(Location).all()
    roads = db.query(Road).all()
    return MapData(
        regions=[
            {"id": r.id, "name": r.name, "parent_id": r.parent_id}
            for r in regions
        ],
        locations=locations,
        roads=roads,
    )


@router.post("/travel", response_model=TravelResponse)
def travel_endpoint(req: TravelRequest, db: Session = Depends(get_db)):
    try:
        result = travel(db, req.player_id, req.to_location_id, req.vehicle, req.condition)
    except ValueError as e:
        msg = str(e)
        if "not found" in msg:
            raise HTTPException(status_code=404, detail=msg)
        raise HTTPException(status_code=400, detail=msg)

    profile = db.query(PlayerProfile).filter(PlayerProfile.id == req.player_id).first()
    discover(db, req.player_id, req.to_location_id, profile.world_day)

    return TravelResponse(
        from_=result["from"],
        to=result["to"],
        duration=result["duration"],
        vehicle=result["vehicle"],
        arrival_time=result["arrival_time"],
        world_day=result["world_day"],
    )


@router.get("/discoveries/{player_id}")
def list_discoveries(player_id: int, db: Session = Depends(get_db)):
    return get_discoveries(db, player_id)


@router.get("/clock")
def get_clock(player_id: int, db: Session = Depends(get_db)):
    profile = db.query(PlayerProfile).filter(PlayerProfile.id == player_id).first()
    if not profile:
        raise HTTPException(status_code=404, detail=f"Player {player_id} not found")
    return {"world_day": profile.world_day, "world_time": profile.world_time}


@router.get("/timeline")
def get_timeline(player_id: int, db: Session = Depends(get_db)):
    profile = db.query(PlayerProfile).filter(PlayerProfile.id == player_id).first()
    if not profile:
        raise HTTPException(status_code=404, detail=f"Player {player_id} not found")
    events = (
        db.query(TimelineEvent)
        .filter(TimelineEvent.player_id == player_id)
        .order_by(TimelineEvent.world_day.asc(), TimelineEvent.id.asc())
        .all()
    )
    return [
        {
            "id": e.id,
            "world_day": e.world_day,
            "name": e.name,
            "description": e.description,
            "event_type": e.event_type,
        }
        for e in events
    ]