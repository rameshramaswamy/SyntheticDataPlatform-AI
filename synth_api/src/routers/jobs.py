from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession
from synth_api.src.models.schemas import JobCreateRequest, JobResponse, User
from synth_api.src.services.auth import AuthService
from synth_api.src.services.policy import LegalPolicyService
from synth_api.src.services.job_manager import JobManager
from synth_api.src.database import get_db
from synth_api.src.middleware.rate_limiter import limiter, get_rate_limit_key
from fastapi import APIRouter, Depends, BackgroundTasks, Request
from synth_api.src.services.cache import CacheService
import json
from sqlalchemy import select


router = APIRouter()

@router.post("/submit", response_model=JobResponse)
@limiter.limit(get_rate_limit_key) # Apply Rate Limit
async def submit_job(
    request: Request, # Required for limiter
    job_request: JobCreateRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(AuthService.get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # Inject user into request state for Rate Limiter to see Tier in future calls
    request.state.user = current_user

    # 1. Policy & Audit
    await LegalPolicyService.enforce_compliance(db, current_user, job_request,background_tasks)
    
    # 2. Create Job (DB + Temporal)
    job_id = await JobManager.create_job(db, current_user.id, job_request)

    return JobResponse(
        job_id=job_id,
        status="SUBMITTED",
        submitted_at=datetime.utcnow()
    )

@router.get("/{job_id}/status")
async def get_status(job_id: str, db: AsyncSession = Depends(get_db)):
    # 1. OPTIMIZATION: Check Cache First
    cached = await CacheService.get_job_status(job_id)
    if cached:
        return json.loads(cached)

    # 2. DB Fallback (Cache Miss)
    # ... fetch from DB (JobManager logic) ...
    # Mocking DB fetch for brevity:
    job_data = {"job_id": job_id, "status": "PROCESSING", "progress": 0.5} 

    # 3. Write to Cache (Short TTL because status changes fast)
    await CacheService.set_job_status(job_id, job_data, ttl=5)
    
    return job_data

@router.get("/", response_model=List[JobResponse])
async def list_jobs(
    limit: int = 20,
    offset: int = 0,
    status: Optional[str] = None,
    current_user = Depends(AuthService.get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # OPTIMIZATION: Filter at DB level + Pagination
    query = select(JobRecord).where(JobRecord.user_id == current_user.id)
    
    if status:
        query = query.where(JobRecord.status == status)
        
    query = query.order_by(JobRecord.created_at.desc()).offset(offset).limit(limit)
    
    result = await db.execute(query)
    jobs = result.scalars().all()
    
    return jobs