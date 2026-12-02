"""AI / Ollama routes."""
from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.services.ollama_service import ollama_service

router = APIRouter()


class SelectModelRequest(BaseModel):
    model_name: str = Field(..., min_length=1)


class TestConnectionRequest(BaseModel):
    model_name: str | None = None


@router.get("/status")
async def ai_status() -> JSONResponse:
    """Check whether the local Ollama service is reachable."""
    result = await ollama_service.check_status()
    return JSONResponse(content={"status": "success", "data": result})


@router.get("/models")
async def ai_models() -> JSONResponse:
    """Return the list of locally available Ollama models."""
    result = await ollama_service.list_models()
    return JSONResponse(content={"status": "success", "data": result})


@router.post("/select-model")
async def select_active_model(payload: SelectModelRequest) -> JSONResponse:
    """Set the active local Ollama model."""
    ollama_service.set_active_model(payload.model_name)
    return JSONResponse(
        content={
            "status": "success",
            "message": f"Active model set to '{payload.model_name}'.",
            "data": {"active_model": payload.model_name},
        }
    )


@router.post("/test-connection")
async def test_ai_connection(payload: TestConnectionRequest = TestConnectionRequest()) -> JSONResponse:
    """Probe Ollama with a minimal test completion."""
    res = await ollama_service.generate_completion(
        prompt="Reply with JSON: {\"ping\": \"pong\"}",
        system_prompt="Return ONLY valid JSON.",
        model=payload.model_name,
        json_format=True,
        timeout=15,
    )
    if not res["success"]:
        raise HTTPException(status_code=503, detail=res["error"])
    return JSONResponse(
        content={
            "status": "success",
            "message": "AI connection test passed.",
            "data": res,
        }
    )
