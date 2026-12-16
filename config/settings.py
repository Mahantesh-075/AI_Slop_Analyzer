from pathlib import Path
from typing import List, Optional
from pydantic_settings import BaseSettings
from pydantic import Field, AnyHttpUrl


class Settings(BaseSettings):
    # App Information
    APP_NAME: str = "AI Slop Analyzer"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"
    DEBUG: bool = False

    # Server Configuration
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    API_PREFIX: str = "/api"

    # Database Configuration (PostgreSQL in production/Docker, SQLite fallback for local testing)
    DATABASE_URL: str = Field(
        default="sqlite:///./ai_slop_analyzer.db",
        description="SQLAlchemy database connection string"
    )

    # Redis & Task Queue
    REDIS_URL: str = "redis://localhost:6379/0"

    # Security & SSRF Limits
    CRAWL_MAX_PAGES: int = 30
    REPO_MAX_MB: int = 500
    FETCH_TIMEOUT_SECONDS: int = 15
    ALLOWED_SCHEMES: List[str] = ["https"]
    USER_AGENT: str = "AISlopAnalyzer/1.0 (+https://github.com/Mahantesh-075/AI_Slop_Analyzer; passive-security-audit)"

    # Base Paths
    BASE_DIR: Path = Path(__file__).resolve().parent.parent
    CONFIG_DIR: Path = BASE_DIR / "config"
    RULES_DIR: Path = BASE_DIR / "rules"
    FIX_TEMPLATES_DIR: Path = BASE_DIR / "fix_templates"

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "case_sensitive": True,
        "extra": "ignore"
    }


settings = Settings()
