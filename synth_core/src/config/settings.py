from pydantic_settings import BaseSettings
from pydantic import Field

class Settings(BaseSettings):
    # --- Infrastructure ---
    ENV: str = Field("dev", pattern="^(dev|prod|staging)$")
    SERVICE_NAME: str = "synth-core-engine"
    
    # --- Inference (vLLM) ---
    VLLM_ENDPOINT: str = "http://localhost:8000/v1"
    VLLM_API_KEY: str = "EMPTY"
    MODEL_NAME: str = "casperhansen/llama-3-8b-instruct-awq"
    INFERENCE_TIMEOUT_SEC: int = 60
    MAX_RETRIES: int = 3
    
    # --- Storage (MinIO/S3) ---
    MINIO_ENDPOINT: str = "http://localhost:9000"
    MINIO_ACCESS_KEY: str
    MINIO_SECRET_KEY: str
    MINIO_BUCKET: str = "raw-synthetic-data"
    MINIO_REGION: str = "us-east-1"
    
    # --- Metadata (Postgres) ---
    # Using async driver: postgresql+asyncpg://...
    POSTGRES_ASYNC_URI: str 
    DB_POOL_SIZE: int = 20
    DB_MAX_OVERFLOW: int = 10

    class Config:
        env_file = ".env"
        extra = "ignore"

settings = Settings()