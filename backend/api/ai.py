from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from backend.ai.inference import generate, generate_json, generate_with_system, stream
from backend.ai.prompts import CHAT_SYSTEM_PROMPT
from backend.api.schemas import GenerateRequest, GenerateResponse, JsonGenerateResponse

router = APIRouter(prefix="/ai", tags=["ai"])


@router.post("/chat")
def chat_endpoint(req: GenerateRequest):
    return generate_with_system(CHAT_SYSTEM_PROMPT, req.prompt, req.max_tokens)


@router.post("/generate", response_model=GenerateResponse)
def generate_endpoint(req: GenerateRequest):
    return generate(req.prompt, req.max_tokens)


@router.post("/generate-json", response_model=JsonGenerateResponse)
def generate_json_endpoint(req: GenerateRequest):
    return generate_json(req.prompt, req.max_tokens)


@router.post("/stream")
def stream_endpoint(req: GenerateRequest):
    def event_gen():
        for token in stream(req.prompt, req.max_tokens, CHAT_SYSTEM_PROMPT):
            yield f"data: {token}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(event_gen(), media_type="text/event-stream")