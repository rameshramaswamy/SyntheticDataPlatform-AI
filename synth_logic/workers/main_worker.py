import asyncio
from temporalio.client import Client
from temporalio.worker import Worker
from synth_logic.src.activities.generation import GenerationActivities
from synth_logic.src.workflows.data_pipeline import SyntheticDataPipeline

async def main():
    client = await Client.connect("localhost:7233")
    
    # Initialize Activities with Heavy Dependencies (Model Loading)
    # This happens ONCE when the worker starts, not per job.
    activities = GenerationActivities()

    worker = Worker(
        client,
        task_queue="synthetic-data-queue",
        workflows=[SyntheticDataPipeline],
        activities=[
            activities.evolve_prompts,
            activities.generate_and_validate_batch # Registered new activity
        ],
        # Enterprise Tuning: Control concurrency to protect vLLM
        max_concurrent_activity_execution_size=20 
    )

    print("👷 Enterprise Worker Started. Listening for jobs...")
    await worker.run()

if __name__ == "__main__":
    asyncio.run(main())