from fastapi import Request
from fastapi.responses import JSONResponse


class AppError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        self.message = message
        self.status_code = status_code


async def error_handler(request: Request, call_next):
    try:
        response = await call_next(request)
        return response
    except AppError as exc:
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": exc.message},
        )
    except Exception as exc:
        return JSONResponse(
            status_code=500,
            content={"error": "Internal server error"},
        )
