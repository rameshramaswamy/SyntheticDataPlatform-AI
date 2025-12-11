from sqlalchemy.ext.asyncio import AsyncSession
from temporalio.client import Client
from synth_api.src.models.db_models import JobRecord
from synth_api.src.models.schemas import JobCreateRequest
from synth_logic.src.workflows.data_pipeline import SyntheticDataPipeline
from synth_api.config.settings import api_settings
import uuid

class JobManager:
    _temporal_client = None

    @classmethod
    async def get_temporal(cls):
        if not cls._temporal_client:
            cls._temporal_client = await Client.connect(api_settings.TEMPORAL_HOST)
        return cls._temporal_client

    @staticmethod
    async def create_job(db: AsyncSession, user_id: str, request: JobCreateRequest) -> str:
        # 1. Create DB Record (State: QUEUED)
        job_id = str(uuid.uuid4())
        
        db_job = JobRecord(
            id=job_id,
            user_id=user_id,
            topic=request.topic,
            schema_name=request.schema_name,
            model_config_json={
                "model": request.model_selection,
                "intent": request.intent,
                "count": request.count
            },
            status="QUEUED"
        )
        db.add(db_job)
        await db.commit()

        # 2. Submit to Temporal
        try:
            client = await JobManager.get_temporal()
            workflow_handle = await client.start_workflow(
                SyntheticDataPipeline.run,
                args=[request.topic, request.schema_name, request.count],
                id=job_id,
                task_queue="synthetic-data-queue",
            )
            
            # Update DB with Temporal ID
            db_job.temporal_workflow_id = workflow_handle.id
            db_job.status = "SUBMITTED"
            await db.commit()
            
            return job_id
            
        except Exception as e:
            # Rollback/Fail status if Temporal fails
            db_job.status = "FAILED_SUBMISSION"
            await db.commit()
            raise e