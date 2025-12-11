from pydantic_settings import BaseSettings

class LogicSettings(BaseSettings):
    # Context / RAG
    ENABLE_RAG: bool = True
    RAG_TOP_K: int = 3
    DEFAULT_EMBEDDING_MODEL: str = "all-MiniLM-L6-v2" # Lightweight, fast
    
    # Validation
    MAX_SEMANTIC_FAILURES_TOLERANCE: float = 0.10 # If >10% fail logic checks, fail batch
    
    # Workflow
    DEFAULT_BATCH_SIZE: int = 50
    WORKFLOW_TIMEOUT_MINUTES: int = 60

    class Config:
        env_prefix = "SYNTH_LOGIC_"

logic_settings = LogicSettings()