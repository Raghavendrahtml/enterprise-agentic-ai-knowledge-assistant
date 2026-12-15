import re
from functools import lru_cache
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from pydantic import BaseModel, Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.schemas import UserRole


class APIUser(BaseModel):
    key: SecretStr
    role: UserRole


def demo_users() -> dict[str, APIUser]:
    """Publicly documented development-only keys; never use for real data."""
    return {
        "demo-viewer": APIUser(key=SecretStr("demo-viewer-key"), role=UserRole.VIEWER),
        "demo-analyst": APIUser(key=SecretStr("demo-analyst-key"), role=UserRole.ANALYST),
        "demo-admin": APIUser(key=SecretStr("demo-admin-key"), role=UserRole.ADMIN),
    }


class Settings(BaseSettings):
    """Settings from environment variables or a local, ignored .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
        hide_input_in_errors=True,
    )

    app_env: Literal["development", "test", "production"] = "development"
    app_users: dict[str, APIUser] = Field(default_factory=demo_users)
    database_url: str = "sqlite:///./knowledge_assistant_v21.db"
    chroma_path: Path = Path("./chroma_data")
    chroma_collection: str = "enterprise_knowledge"

    embedding_provider: Literal["hash", "openai"] = "hash"
    openai_embedding_model: str = "text-embedding-3-small"
    llm_provider: Literal["mock", "openai", "ollama"] = "mock"
    openai_api_key: SecretStr | None = None
    openai_model: str = "gpt-4.1-mini"
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "qwen2.5:1.5b"
    ollama_timeout_seconds: float = Field(default=180, ge=10, le=600)

    top_k: int = Field(default=4, ge=1, le=20)
    chunk_size: int = Field(default=800, ge=200, le=4000)
    chunk_overlap: int = Field(default=120, ge=0, le=1000)
    min_retrieval_score: float = Field(default=0.18, ge=0.0, le=1.0)
    conversation_history_limit: int = Field(default=3, ge=0, le=10)
    max_upload_mb: int = Field(default=10, ge=1, le=50)

    @model_validator(mode="after")
    def check_configuration(self):
        if self.chunk_overlap >= self.chunk_size:
            raise ValueError("CHUNK_OVERLAP must be smaller than CHUNK_SIZE")
        keys = [user.key.get_secret_value() for user in self.app_users.values()]
        if not keys or any(not k.strip() for k in keys) or len(keys) != len(set(keys)):
            raise ValueError("APP_USERS must define unique, nonempty API keys")
        if any(not subject.strip() or len(subject) > 100 for subject in self.app_users):
            raise ValueError("APP_USERS identities must be 1–100 characters")
        if self.app_env == "production" and any(
            len(key) < 32 or key.startswith(("demo-", "change-me")) for key in keys
        ):
            raise ValueError("Production requires unique, randomly generated API keys")
        if self.llm_provider == "ollama" and self.embedding_provider != "hash":
            raise ValueError("Free Ollama mode requires EMBEDDING_PROVIDER=hash")
        if self.embedding_provider == "openai" or self.llm_provider == "openai":
            if not self.openai_api_key or not self.openai_api_key.get_secret_value():
                raise ValueError("OPENAI_API_KEY is required for OpenAI providers")
        if self.llm_provider == "ollama":
            url = urlsplit(self.ollama_base_url)
            if (
                url.scheme != "http"
                or url.hostname not in {"127.0.0.1", "localhost", "::1"}
                or url.username is not None
                or url.password is not None
                or url.path not in {"", "/"}
                or url.query
                or url.fragment
            ):
                raise ValueError("OLLAMA_BASE_URL must be a local loopback HTTP origin")
            try:
                port = url.port
            except ValueError as exc:
                raise ValueError("OLLAMA_BASE_URL must specify a valid port") from exc
            if port is None:
                raise ValueError("OLLAMA_BASE_URL must specify the local server port")
            if (
                not re.fullmatch(
                    r"[A-Za-z0-9][A-Za-z0-9_.-]*(?::[A-Za-z0-9][A-Za-z0-9_.-]*)?", self.ollama_model
                )
                or "cloud" in self.ollama_model.lower()
            ):
                raise ValueError("OLLAMA_MODEL must name a local model, not a cloud model")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
