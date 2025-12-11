from sqlalchemy import Column, String, Integer, DateTime, JSON, Boolean, Text
from sqlalchemy.orm import declarative_base
from datetime import datetime
import uuid

Base = declarative_base()

class JobRecord(Base):
    __tablename__ = "jobs"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, index=True, nullable=False)
    topic = Column(String, nullable=False)
    schema_name = Column(String, nullable=False)
    model_config_json = Column(JSON, nullable=False) # Stores model selected, intent
    status = Column(String, default="QUEUED", index=True) # QUEUED, PROCESSING, COMPLETED, FAILED
    temporal_workflow_id = Column(String, unique=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    result_path = Column(String, nullable=True) # S3 Path
    callback_url = Column(String, nullable=True)

class ComplianceAuditLog(Base):
    """
    Enterprise Requirement: Immutable log of all access decisions.
    """
    __tablename__ = "compliance_audit_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    user_id = Column(String, index=True)
    user_tier = Column(String)
    action = Column(String) # e.g., "SUBMIT_JOB"
    resource_requested = Column(String) # e.g., "model:mistral-large"
    decision = Column(Boolean) # True=Allow, False=Deny
    deny_reason = Column(Text, nullable=True)