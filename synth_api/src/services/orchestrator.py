from temporalio.client import Client
from synth_logic.src.workflows.data_pipeline import SyntheticDataPipeline # Import Phase 2 Workflow
from synth_api.config.settings import api_settings
import uuid

class WorkflowService:
    _client = None

    @classmethod
    async def get_client(cls):
        if not cls._client:
            cls._client = await Client.connect(api_settings.TEMPORAL_HOST)
        return cls._client

    @staticmethod
    async def submit_job(request: object) -> str:
        client = await WorkflowService.get_client()
        job_id = str(uuid.uuid4())
        
        # Trigger Phase 2 Workflow
        # Note: In Phase 2, we updated run signature to (topic, schema_name, total_records)
        await client.start_workflow(
            SyntheticDataPipeline.run,
            args=[request.topic, request.schema_name, request.count],
            id=job_id,
            task_queue="synthetic-data-queue",
        )
        
        return job_id