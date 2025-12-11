import asyncio
import uuid
import sys
from src.inference.batch_processor import BatchProcessor
from src.utils.telemetry import logger

async def run_optimized_pipeline():
    job_id = str(uuid.uuid4())
    
    # Simulate a user requesting 100 rows of data
    base_prompt = "Generate a unique JSON customer profile for a bank."
    prompts = [f"{base_prompt} ID: {i}" for i in range(100)]
    
    logger.info("Initializing Optimized Batch Processor...")
    
    # Concurrency=50 means 50 requests are in flight to vLLM at any given second.
    # vLLM will batch these internally.
    processor = BatchProcessor(concurrency=50)
    
    try:
        await processor.run_batch(job_id, prompts)
    except KeyboardInterrupt:
        logger.warning("Job cancelled by user")
    except Exception as e:
        logger.exception("Critical Failure")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(run_optimized_pipeline())