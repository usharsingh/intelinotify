"""
Application settings using Pydantic for validation.
"""
from pydantic_settings import BaseSettings
from functools import lru_cache
from typing import Optional


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Database Configuration
    DATABASE_URL: str
    DATABASE_POOL_SIZE: int = 10
    DATABASE_MAX_OVERFLOW: int = 20
    
    # Redis Configuration
    REDIS_URL: str = "redis://localhost:6379/0"
    
    # API Configuration
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    API_RELOAD: bool = True
    API_WORKERS: int = 4
    
    # Security
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # Monitoring Configuration
    DEFAULT_MONITORING_INTERVAL: int = 3600  # seconds
    MAX_RETRY_ATTEMPTS: int = 3
    RETRY_BACKOFF_FACTOR: int = 2
    REQUEST_TIMEOUT: int = 30
    
    # Feature Extraction
    SIMILARITY_THRESHOLD: float = 0.8
    SIMILARITY_METHOD: str = "cosine"
    
    # ML Configuration
    ML_MODEL_PATH: str = "models/classifier.pkl"
    ML_CONFIDENCE_HIGH_THRESHOLD: float = 0.8
    ML_CONFIDENCE_MEDIUM_THRESHOLD: float = 0.5
    
    # Notification Configuration
    NOTIFICATION_BATCH_WINDOW: int = 300  # seconds
    SMTP_HOST: Optional[str] = None
    SMTP_PORT: int = 587
    SMTP_USER: Optional[str] = None
    SMTP_PASSWORD: Optional[str] = None
    SLACK_WEBHOOK_URL: Optional[str] = None
    
    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FILE: str = "logs/intellinotify.log"
    
    # CORS
    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:5173"
    
    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
