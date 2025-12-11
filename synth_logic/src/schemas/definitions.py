from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional

# Example Schema for  Goal (Banking)
class Transaction(BaseModel):
    transaction_id: str
    amount: float
    currency: str = Field(description="ISO 4217 Currency Code", pattern="^[A-Z]{3}$")
    merchant: str
    category: str = Field(description="e.g., Food, Travel, Utilities")

class CustomerProfile(BaseModel):
    customer_id: str
    full_name: str
    email: str
    risk_score: int = Field(ge=0, le=100)
    recent_transactions: List[Transaction]
    
    class Config:
        json_schema_extra = {
            "example": {
                "full_name": "John Doe",
                "risk_score": 15
            }
        }