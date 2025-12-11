from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from synth_api.src.database import get_db
from synth_api.src.models.db_models import JobRecord
from synth_api.src.services.storage import StorageService
from synth_api.src.services.auth import AuthService

router = APIRouter()

@router.get("/{job_id}/download")
async def get_dataset_link(
    job_id: str,
    current_user = Depends(AuthService.get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # 1. Fetch Job Metadata
    job = await db.get(JobRecord, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
        
    # 2. RBAC Check
    if job.user_id != current_user.id and "admin" not in current_user.roles:
        raise HTTPException(status_code=403, detail="Not authorized to access this dataset")

    if not job.result_path:
        raise HTTPException(status_code=400, detail="Job not finished or no data generated")

    # 3. OPTIMIZATION: Generate Link
    # We strip the bucket name if the path is stored as "bucket/key"
    # Assuming result_path is stored like "synthetic/banking/uuid.parquet"
    storage = StorageService()
    download_url = storage.generate_download_url(job.result_path)
    
    return {
        "job_id": job_id,
        "download_url": download_url,
        "expires_in_seconds": 3600
    }