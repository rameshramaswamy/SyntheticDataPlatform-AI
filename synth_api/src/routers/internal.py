from fastapi import APIRouter, BackgroundTasks, Depends
from synth_api.src.services.notifications import NotificationService
from synth_api.src.database import get_db
from sqlalchemy.ext.asyncio import AsyncSession
from synth_api.src.models.db_models import JobRecord

router = APIRouter()

# Protected by an Internal API Key (e.g., passed by Temporal Worker)
@router.post("/callbacks/job-complete")
async def internal_job_complete_hook(
    payload: dict, # {job_id: str, status: str, result_path: str}
    bg_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    """
    Called by Phase 2 Temporal Worker when a workflow finishes.
    """
    job = await db.get(JobRecord, payload['job_id'])
    if job and job.callback_url:
        # Prepare user payload
        user_notification = {
            "event": "job.completed",
            "job_id": job.id,
            "status": payload['status'],
            "download_link": f"/api/v1/datasets/{job.id}/download" # Or full URL
        }
        
        # Dispatch to user's webhook asynchronously
        bg_tasks.add_task(NotificationService.send_webhook, job.callback_url, user_notification)
    
    return {"status": "ok"}