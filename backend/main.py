from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from backend.core.config import settings
from backend.core.logging import logger
from backend.core.error import error_handler, AppError
from backend.api.characters import router as characters_router
from backend.api.world import router as world_router
from backend.api.ai import router as ai_router
from backend.api.npc import router as npc_router
from backend.api.quests import router as quests_router
from backend.api.factions import router as factions_router
from backend.api.economy import router as economy_router
from backend.api.military import router as military_router
from backend.api.simulation import router as simulation_router
from backend.core.version import APP_VERSION, SAVE_VERSION

app = FastAPI(title="Thien Ha Kieu Hung", version="0.1.0")
app.middleware("http")(error_handler)
app.include_router(characters_router)
app.include_router(world_router)
app.include_router(ai_router)
app.include_router(npc_router)
app.include_router(quests_router)
app.include_router(factions_router)
app.include_router(economy_router)
app.include_router(military_router)
app.include_router(simulation_router)


@app.get("/health")
async def health() -> dict:
    logger.info("Health check called")
    return {"status": "ok"}


@app.get("/version")
async def version() -> dict:
    return {"version": APP_VERSION, "save_version": SAVE_VERSION}


@app.post("/shutdown")
async def shutdown() -> dict:
    import os
    import threading

    try:
        from backend.ai import runtime as ai_runtime

        rt = ai_runtime._runtime
        if rt is not None and hasattr(rt, "shutdown"):
            rt.shutdown()
    except Exception as exc:  # noqa: BLE001
        logger.warning("shutdown: AI runtime stop failed: %s", exc)

    threading.Timer(0.5, lambda: os._exit(0)).start()
    return {"status": "shutting down"}


_dist = Path(__file__).resolve().parent.parent / "frontend" / "dist"
if _dist.exists():
    app.mount("/", StaticFiles(directory=str(_dist), html=True), name="frontend")
