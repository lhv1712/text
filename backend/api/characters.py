from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.api.schemas import CharacterCreateRequest, CharacterResponse, SaveRequest
from backend.database.connection import get_db
from backend.engine.character import create_character, load_character, save_character

router = APIRouter(prefix="/characters", tags=["characters"])


@router.post("", response_model=CharacterResponse, status_code=201)
def create(req: CharacterCreateRequest, db: Session = Depends(get_db)):
    try:
        char = create_character(db, req.name, req.background, req.location_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return load_character(db, char.id)


@router.get("/{character_id}", response_model=CharacterResponse)
def get(character_id: int, db: Session = Depends(get_db)):
    try:
        return load_character(db, character_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/{character_id}/save", status_code=201)
def save(character_id: int, req: SaveRequest, db: Session = Depends(get_db)):
    try:
        game_save = save_character(db, character_id, req.name)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    return {"id": game_save.id, "name": game_save.name}