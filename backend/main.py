from fastapi import FastAPI
from backend.core.config import settings
from backend.core.logging import logger
from backend.core.error import error_handler, AppError

app = FastAPI(title="Thien Ha Kieu Hung", version="0.1.0")
app.middleware("http")(error_handler)


@app.get("/health")
async def health() -> dict:
    logger.info("Health check called")
    return {"status": "ok"}
