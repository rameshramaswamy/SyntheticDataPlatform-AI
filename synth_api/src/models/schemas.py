from pydantic import BaseModel, Field
from typing import Literal, Optional, List
from uuid import UUID
from datetime import datetime

# --- User & Auth ---
class User(BaseModel):
    id: str
    username: str
    tier: Literal["free", "enterprise"]
    roles: List[str] = []

# --- Job Requests ---
class JobCreateRequest(BaseModel):
    topic: str = Field(..., min_length=5, description="What to generate data about")
    schema_name: str = Field(..., description="Registered Schema ID (e.g., banking_customer_v1)")
    count: int = Field(default=10, ge=1, le=1000)
    
    # Compliance Fields
    model_selection: str = Field(..., description="Model ID (e.g., llama-3-8b, mistral-large)")
    intent: Literal["research", "commercial"] = Field(..., description="Legal usage intent")
    callback_url: Optional[str] = Field(None, description="Webhook URL to call when job completes")

class JobResponse(BaseModel):
    job_id: str
    status: str
    submitted_at: datetime
    message: str = "Job submitted successfully"

class JobStatus(BaseModel):
    job_id: str
    status: str
    progress: float
    result_url: Optional[str] = None