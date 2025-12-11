from pydantic_settings import BaseSettings
from typing import Optional

class APISettings(BaseSettings):
    API_V1_STR: str = "/api/v1"
    PROJECT_NAME: str = "SynthData Platform"
    ENV: str = "production"
    
    # Auth
    AUTH_SECRET_KEY: str = "prod_secret_key_change_me"
    AUTH_ALGORITHM: str = "HS256"
    
    # OPA
    OPA_URL: str = "http://localhost:8181/v1/data/synth/compliance"
    ENABLE_LOCAL_OPA_FALLBACK: bool = True
    
    # Infrastructure
    TEMPORAL_HOST: str = "localhost:7233"
    # Async Postgres connection
    POSTGRES_ASYNC_URI: str = "postgresql+asyncpg://synth_admin:secure_password@localhost:5432/synth_metadata"
    
    # Rate Limiting
    LIMIT_FREE_TIER: str = "10/minute"
    LIMIT_ENTERPRISE_TIER: str = "1000/minute"

    class Config:
        env_prefix = "SYNTH_API_"

api_settings = APISettings()