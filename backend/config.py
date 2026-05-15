import os
from dotenv import load_dotenv
from pydantic_settings import BaseSettings

load_dotenv()


class Settings(BaseSettings):
    """Application configuration settings"""

    # API Configuration
    API_TITLE: str = "Prompt Injection Security Application"
    API_VERSION: str = "1.0.0"
    API_DESCRIPTION: str = "Comprehensive guide to prompt injection attacks and defenses"

    # OpenAI Configuration
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-3.5-turbo"

    # Security Configuration
    ENABLE_DETECTION: bool = True
    ENABLE_SANITIZATION: bool = True
    MAX_TOKENS: int = 2000
    TEMPERATURE: float = 0.7

    # Rate Limiting
    RATE_LIMIT_REQUESTS: int = 100
    RATE_LIMIT_WINDOW: int = 3600

    # Logging
    LOG_LEVEL: str = "INFO"

    # Demo mode (no real OpenAI calls needed)
    DEMO_MODE: bool = True

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
