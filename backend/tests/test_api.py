"""
Basic smoke tests for BizForge AI backend.
Run with: pytest tests/ -v
(Requires the venv to be active and dependencies installed.)
"""
import pytest
from httpx import AsyncClient, ASGITransport

from app.main import app


@pytest.mark.asyncio
async def test_health_check():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "success"
    assert "BizForge AI" in body["message"]


@pytest.mark.asyncio
async def test_ai_status_returns_valid_structure():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/ai/status")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "success"
    data = body["data"]
    assert "reachable" in data
    assert "url" in data
    assert "message" in data


@pytest.mark.asyncio
async def test_ai_models_returns_valid_structure():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/ai/models")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "success"
    data = body["data"]
    assert "available" in data
    assert "models" in data
    assert "count" in data
    assert isinstance(data["models"], list)

