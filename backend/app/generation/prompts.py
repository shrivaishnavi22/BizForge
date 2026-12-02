"""
Prompt templates for BizForge AI Code Generation Engine.
Used for focused LLM calls to customize or generate domain-specific modules.
"""
from __future__ import annotations

CUSTOM_MODULE_SYSTEM_PROMPT = """You are an expert full-stack software engineer.
Your task is to generate clean, production-ready, typed code for a requested software module.
CRITICAL RULES:
1. Output ONLY the raw source code. No explanations, no markdown conversational wrappers.
2. Ensure full syntax validity (Python 3.13 or React 19 / JSX).
3. Follow security best practices. Never hardcode credentials.
"""

def build_custom_logic_prompt(module_name: str, features: list[str], tech_stack: str) -> str:
    features_list = "\n".join(f"- {f}" for f in features)
    return f"""Implement the business logic and API endpoints for module: {module_name}

Target Technology: {tech_stack}
Requested Features:
{features_list}

Requirements:
- Input validation using Pydantic.
- Proper error handling and HTTP status codes.
- Return clean, runnable Python code.
"""

