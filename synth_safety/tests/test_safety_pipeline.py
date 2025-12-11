import asyncio
import time
import logging
from synth_safety.src.pii.scrubber import PIIScrubber
from synth_safety.src.evaluation.critic import DataQualityCritic
from synth_safety.src.guardrails.prompt_filter import PromptSafetyFilter

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("EnterpriseTest")

async def run_enterprise_benchmark():
    # 1. Setup Data
    logger.info("Generating 100 mock records...")
    mock_data = []
    for i in range(100):
        mock_data.append({
            "id": i,
            "info": f"User John Doe {i} (SSN: 999-00-{1000+i}) contacted support.",
            "api_key": f"sk-{'a'*32}" if i % 10 == 0 else "" # Inject some custom PII
        })

    # 2. Test Parallel PII Scrubbing
    scrubber = PIIScrubber()
    start_t = time.perf_counter()
    
    clean_data = await scrubber.scrub_batch_async(mock_data)
    
    end_t = time.perf_counter()
    logger.info(f"⚡ PII Scrubbing Time: {(end_t - start_t):.4f}s for 100 records")
    logger.info(f"   Verification (Row 0): {clean_data[0]['info']}")
    # Verify Custom Recognizer
    if clean_data[0]['api_key']:
        logger.info(f"   Verification (API Key): {clean_data[0]['api_key']}")

    # 3. Test Batched Evaluation
    critic = DataQualityCritic()
    start_t = time.perf_counter()
    
    final_data, report = await critic.evaluate_dataset("Customer Support Logs", clean_data)
    
    end_t = time.perf_counter()
    logger.info(f"⚡ Batched Evaluation Time: {(end_t - start_t):.4f}s")
    logger.info(f"📊 Report: {report}")

    # Shutdown Scrubber Pool
    scrubber.shutdown()

if __name__ == "__main__":
    asyncio.run(run_enterprise_benchmark())