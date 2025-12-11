from pydantic_settings import BaseSettings
from typing import List, Dict

class SafetySettings(BaseSettings):
    # --- PII Configuration ---
    PII_CONFIDENCE_THRESHOLD: float = 0.85
    # Standard Entities to redact
    PII_ENTITIES: List[str] = ["PERSON", "EMAIL_ADDRESS", "PHONE_NUMBER", "US_SSN", "CREDIT_CARD", "IP_ADDRESS"]
    # CPU Parallelism for Scrubbing
    PII_WORKER_COUNT: int = 4 
    
    # Custom Regex Recognizers (Enterprise Feature)
    # Format: {"EntityName": ["RegexPattern1", "RegexPattern2"]}
    CUSTOM_PII_PATTERNS: Dict[str, List[str]] = {
        "INTERNAL_ID": [r"\b[A-Z]{2}-\d{6}\b"], # e.g., AB-123456
        "API_KEY": [r"sk-[a-zA-Z0-9]{32,}"]
    }

    # --- Safety & Guardrails ---
    SAFETY_MODEL_NAME: str = "meta-llama/Llama-Guard-3-8B"
    BLOCK_UNSAFE_PROMPTS: bool = True
    GUARDRAIL_CACHE_SIZE: int = 1000  # LRU Cache size

    # --- Quality Critic (Cost Optimization) ---
    CRITIC_MODEL_NAME: str = "casperhansen/llama-3-8b-instruct-awq"
    MIN_QUALITY_SCORE: int = 3
    # Enterprise Pattern: Don't evaluate 100% of rows if dataset is huge.
    # Evaluate 100% if batch < 1000, else 10% sample.
    CRITIC_SAMPLING_RATE: float = 0.10 
    CRITIC_BATCH_SIZE: int = 10  # Pack 10 rows per LLM Prompt

    class Config:
        env_prefix = "SYNTH_SAFETY_"

safety_settings = SafetySettings()