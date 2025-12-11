import asyncio
from src.inference.engine import AsyncInferenceEngine
from src.storage.blob_store import BlobStore
from src.storage.meta_store import AsyncMetaStore
from src.config.settings import settings
from src.utils.telemetry import logger
from pydantic import BaseModel

# Define a strict schema for the synthetic data
class CustomerProfile(BaseModel):
    name: str
    age: int
    credit_score: int
    is_active: bool

class BatchProcessor:
    def __init__(self, concurrency: int = 50):
        self.engine = AsyncInferenceEngine()
        self.blob_store = BlobStore()
        self.meta_store = AsyncMetaStore()
        # OPTIMIZATION: Semaphore limits client-side concurrency to avoid OOM
        self.semaphore = asyncio.Semaphore(concurrency) 

    async def process_prompt(self, prompt: str, index: int) -> dict:
        async with self.semaphore:
            try:
                # OPTIMIZATION: Passing the schema to the GPU
                result = await self.engine.generate(
                    prompt, 
                    json_schema=CustomerProfile.model_json_schema()
                )
                return {
                    "index": index,
                    "response": result["content"], # This is now GUARANTEED to be valid JSON
                    "metrics": result["metrics"],
                    "status": "success"
                }
            except Exception as e:
                logger.error(f"Row {index} failed: {e}")
                return {"index": index, "status": "failed", "error": str(e)}

    async def run_batch(self, job_id: str, prompts: list[str]):
        """
        OPTIMIZATION:
        1. Process prompts in parallel (Fan-out)
        2. Buffer results in memory
        3. Save to S3 in chunks (Fan-in)
        """
        logger.info(f"Starting Batch Job {job_id} with {len(prompts)} prompts")
        await self.meta_store.init_db()
        
        chunk_size = 20 # Save to S3 every 20 records
        results_buffer = []
        batch_id = 0

        # Create tasks
        tasks = [self.process_prompt(p, i) for i, p in enumerate(prompts)]
        
        # Process as they complete
        for future in asyncio.as_completed(tasks):
            result = await future
            results_buffer.append(result)

            # Flush buffer if full
            if len(results_buffer) >= chunk_size:
                await self._flush_buffer(job_id, batch_id, results_buffer)
                batch_id += 1
                results_buffer = [] # Clear buffer

        # Flush remaining
        if results_buffer:
            await self._flush_buffer(job_id, batch_id, results_buffer)
        
        logger.info(f"Batch Job {job_id} Complete.")

    async def _flush_buffer(self, job_id: str, batch_id: int, data: list):
        # 1. Save Compressed Blob
        path = await self.blob_store.save_batch_compressed(job_id, batch_id, data)
        
        # 2. Log Batch Metadata to DB
        # We assume the first record's model is representative
        await self.meta_store.log_generation(
            job_id=job_id,
            model=settings.MODEL_NAME,
            path=path,
            meta={"batch_size": len(data), "batch_id": batch_id}
        )
        logger.info(f"Flushed batch {batch_id} to {path}")