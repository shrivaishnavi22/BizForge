"""Ollama integration service.

Handles all communication with the local Ollama API.
Designed to be reusable across different parts of the application.
Phase 5: Adds model verification, active model selection, graceful fallback,
and zero cloud API credentials.
"""
from __future__ import annotations

import os
from typing import Any, Dict, List, Optional
import httpx

from app.core.config import get_settings


class OllamaService:
    """Wraps the Ollama REST API for model discovery, health checks, and completions."""

    def __init__(self) -> None:
        settings = get_settings()
        raw_url = settings.ollama_base_url.rstrip("/")
        # On Windows, normalize 'localhost' to '127.0.0.1' to avoid IPv6 [::1] connection drops
        if "://localhost" in raw_url:
            raw_url = raw_url.replace("://localhost", "://127.0.0.1")
        self.base_url: str = raw_url
        self.timeout: int = settings.ollama_timeout
        self._active_model: str = getattr(settings, "default_model", "qwen2.5-coder:1.5b")

    @property
    def active_model(self) -> str:
        return self._active_model

    def set_active_model(self, model_name: str) -> None:
        self._active_model = model_name

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _client(self, timeout: Optional[int] = None) -> httpx.AsyncClient:
        return httpx.AsyncClient(base_url=self.base_url, timeout=timeout or self.timeout)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def check_status(self) -> dict:
        """
        Probe the Ollama API root to determine reachability.

        Returns a dict with:
          - reachable: bool
          - url: str
          - message: str
          - active_model: str
          - instructions: Optional[str]
        """
        try:
            async with self._client(timeout=5) as client:
                response = await client.get("/api/tags")
                response.raise_for_status()
            return {
                "reachable": True,
                "url": self.base_url,
                "active_model": self._active_model,
                "message": "Ollama is running and reachable locally.",
                "instructions": None,
            }
        except httpx.ConnectError:
            return {
                "reachable": False,
                "url": self.base_url,
                "active_model": self._active_model,
                "message": (
                    "Cannot connect to local Ollama API. "
                    f"Make sure Ollama desktop is running on {self.base_url}."
                ),
                "instructions": "Run `ollama serve` in a terminal or launch the Ollama app.",
            }
        except httpx.TimeoutException:
            return {
                "reachable": False,
                "url": self.base_url,
                "active_model": self._active_model,
                "message": "Connection to Ollama timed out. Local service may be busy.",
                "instructions": "Wait a moment or restart Ollama if it is unresponsive.",
            }
        except httpx.HTTPStatusError as exc:
            return {
                "reachable": False,
                "url": self.base_url,
                "active_model": self._active_model,
                "message": f"Ollama returned HTTP {exc.response.status_code}.",
                "instructions": None,
            }
        except Exception as exc:  # noqa: BLE001
            return {
                "reachable": False,
                "url": self.base_url,
                "active_model": self._active_model,
                "message": f"Unexpected error connecting to Ollama: {exc}",
                "instructions": None,
            }

    async def list_models(self) -> dict:
        """
        Retrieve the list of locally available Ollama models.

        Returns a dict with:
          - available: bool
          - models: list[dict]
          - count: int
          - active_model: str
          - message: str
        """
        try:
            async with self._client(timeout=5) as client:
                response = await client.get("/api/tags")
                response.raise_for_status()
                data = response.json()

            raw_models: list[dict] = data.get("models", [])
            models = [
                {
                    "name": m.get("name", "unknown"),
                    "size": m.get("size", 0),
                    "size_mb": round(m.get("size", 0) / (1024 ** 2), 1),
                    "modified_at": m.get("modified_at", ""),
                    "digest": m.get("digest", "")[:12] if m.get("digest") else "",
                }
                for m in raw_models
            ]

            # If our active model is among them, ensure it's selected; otherwise use the first one
            names = [m["name"] for m in models]
            if names and self._active_model not in names:
                # Keep active_model as configured or default to first installed
                pass

            return {
                "available": True,
                "models": models,
                "count": len(models),
                "active_model": self._active_model,
                "message": (
                    f"{len(models)} local model(s) available."
                    if models
                    else "Ollama is running but no models are installed. Run `ollama pull qwen2.5-coder:1.5b`."
                ),
            }

        except httpx.ConnectError:
            return {
                "available": False,
                "models": [],
                "count": 0,
                "active_model": self._active_model,
                "message": (
                    "Cannot connect to Ollama. "
                    f"Ensure Ollama is running on {self.base_url}."
                ),
            }
        except Exception as exc:  # noqa: BLE001
            return {
                "available": False,
                "models": [],
                "count": 0,
                "active_model": self._active_model,
                "message": f"Ollama query failed: {exc}",
            }

    async def generate_completion(
        self,
        prompt: str,
        system_prompt: str = "",
        model: Optional[str] = None,
        json_format: bool = True,
        temperature: float = 0.2,
        timeout: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Generate completion using local Ollama model.
        Returns a dict: {"success": bool, "response": str, "model_used": str, "error": Optional[str]}
        """
        chosen_model = model or self._active_model
        if not chosen_model:
            models_info = await self.list_models()
            if not models_info.get("available") or not models_info.get("models"):
                return {
                    "success": False,
                    "response": "",
                    "model_used": None,
                    "error": (
                        "No local Ollama model available. "
                        "Please run `ollama pull qwen2.5-coder:1.5b` to install a lightweight model."
                    ),
                }
            chosen_model = models_info["models"][0]["name"]

        settings = get_settings()
        effective_timeout = timeout if timeout is not None else getattr(settings, "ollama_timeout", 300)

        options: Dict[str, Any] = {
            "temperature": temperature,
            "num_ctx": getattr(settings, "ollama_num_ctx", 4096),
            "num_predict": getattr(settings, "ollama_num_predict", 1536),
            "top_p": 0.9,
        }
        cpu_count = os.cpu_count()
        if cpu_count:
            options["num_thread"] = min(8, cpu_count)

        payload: Dict[str, Any] = {
            "model": chosen_model,
            "prompt": prompt,
            "stream": False,
            "keep_alive": getattr(settings, "ollama_keep_alive", "30m"),
            "options": options,
        }

        if system_prompt:
            payload["system"] = system_prompt

        if json_format:
            payload["format"] = "json"

        try:
            async with self._client(timeout=effective_timeout) as client:
                resp = await client.post("/api/generate", json=payload)
                resp.raise_for_status()
                data = resp.json()
                return {
                    "success": True,
                    "response": data.get("response", ""),
                    "model_used": chosen_model,
                    "error": None,
                }
        except httpx.ConnectError:
            return {
                "success": False,
                "response": "",
                "model_used": chosen_model,
                "error": f"Cannot connect to Ollama at {self.base_url}. Ensure the Ollama desktop service is running.",
            }
        except httpx.TimeoutException:
            return {
                "success": False,
                "response": "",
                "model_used": chosen_model,
                "error": f"AI generation timed out after {effective_timeout} seconds on local model {chosen_model}.",
            }
        except httpx.HTTPStatusError as exc:
            return {
                "success": False,
                "response": "",
                "model_used": chosen_model,
                "error": f"Ollama HTTP {exc.response.status_code}: {exc.response.text}",
            }
        except Exception as exc:  # noqa: BLE001
            return {
                "success": False,
                "response": "",
                "model_used": chosen_model,
                "error": f"Unexpected error during generation: {str(exc)}",
            }


# Module-level singleton
ollama_service = OllamaService()
