from sqlalchemy.orm import Session

from backend.database.models import DiscoveredLocation, Location


def discover(db: Session, player_id: int, location_id: int, day: int) -> DiscoveredLocation:
    existing = (
        db.query(DiscoveredLocation)
        .filter(
            DiscoveredLocation.player_id == player_id,
            DiscoveredLocation.location_id == location_id,
        )
        .first()
    )
    if existing:
        return existing

    loc = db.query(Location).filter(Location.id == location_id).first()
    if not loc:
        raise ValueError(f"Location {location_id} not found")

    entry = DiscoveredLocation(
        player_id=player_id, location_id=location_id, discovered_day=day
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


def get_discoveries(db: Session, player_id: int) -> list[dict]:
    rows = (
        db.query(DiscoveredLocation, Location)
        .join(Location, DiscoveredLocation.location_id == Location.id)
        .filter(DiscoveredLocation.player_id == player_id)
        .all()
    )
    return [
        {
            "location_id": loc.id,
            "name": loc.name,
            "location_type": loc.location_type,
            "x": loc.x,
            "y": loc.y,
            "discovered_day": entry.discovered_day,
        }
        for entry, loc in rows
    ]