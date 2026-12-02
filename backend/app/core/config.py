"""
BizForge AI Backend Configuration
Loads settings from environment variables / .env file.
"""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_name: str = "BizForge AI"
    app_version: str = "0.1.0"
    environment: str = "development"  # "development" | "production" | "testing"
    debug: bool = False

    # Server
    host: str = "0.0.0.0"
    port: int = 8000

    # Security & JWT
    jwt_secret_key: str = "bizforge-ai-jwt-secret-key-change-in-production-2026"
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 1440  # 24 hours
    admin_default_email: str = "admin@bizforge.ai"
    admin_default_password: str = "Admin123!"
    auth_required: bool = True  # Enforce authentication on all user-owned resources

    def validate_production_security(self) -> None:
        """Ensure default credentials and secrets are not enabled in production."""
        if self.environment.lower() == "production":
            insecure = []
            if self.jwt_secret_key == "bizforge-ai-jwt-secret-key-change-in-production-2026":
                insecure.append("JWT_SECRET_KEY must be changed from the default test secret in production.")
            if self.admin_default_password == "Admin123!":
                insecure.append("ADMIN_DEFAULT_PASSWORD must be changed from the default test password in production.")
            if insecure:
                raise ValueError("CRITICAL SECURITY ERROR: Insecure production configuration!\n" + "\n".join(insecure))

    # Database
    mongodb_url: str = "mongodb://localhost:27017"
    mongodb_db_name: str = "bizforge_ai"
    database_backend: str = "auto"  # "auto" | "mongodb" | "json"

    # CORS — comma-separated list in .env, parsed as str here then split in main
    allowed_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Ollama
    ollama_base_url: str = "http://localhost:11434"
    ollama_timeout: int = 300
    ollama_num_ctx: int = 4096
    ollama_num_predict: int = 1536
    ollama_keep_alive: str = "30m"
    default_model: str = "qwen2.5-coder:1.5b"

    @property
    def cors_origins(self) -> list[str]:
        return [o.strip() for o in self.allowed_origins.split(",") if o.strip()]

@lru_cache()
def get_settings() -> Settings:
    """Return a cached Settings instance (singleton)."""
    return Settings()

# Backward‑compatible alias for legacy test suite
settings = get_settings()



