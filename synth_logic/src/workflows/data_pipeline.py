from datetime import timedelta
from temporalio import workflow
from temporalio.common import RetryPolicy

with workflow.unsafe.imports_passed_through():
    from synth_logic.src.activities.generation import GenerationActivities

@workflow.defn
class SyntheticDataPipeline:
    @workflow.run
    async def run(self, topic: str, schema_name: str, total_records: int) -> dict:
        workflow.logger.info(f"Starting Enterprise Pipeline: {topic} ({schema_name})")

        records_per_batch = 10 # Keep small for latency in demo
        num_scenarios = max(1, total_records // records_per_batch)
        
        # Retry Policy: Fast retries for network blips, give up on logic errors
        retry_policy = RetryPolicy(
            initial_interval=timedelta(seconds=2),
            maximum_interval=timedelta(seconds=30),
            maximum_attempts=5
        )

        # Step 1: Evol-Instruct (Generate Scenarios)
        scenarios = await workflow.execute_activity(
            GenerationActivities.evolve_prompts,
            args=[topic, num_scenarios],
            start_to_close_timeout=timedelta(minutes=5),
            retry_policy=retry_policy
        )

        # Step 2: Map (Parallel Generation & Validation)
        MAX_TOKEN_BUDGET = 1_000_000 # Safety Limit (e.g., ~1M tokens)
        current_token_usage = 0

        futures = []
        for scenario in scenarios:
            # CHECK BUDGET before scheduling
            if current_token_usage > MAX_TOKEN_BUDGET:
                workflow.logger.warning("Token Budget Exceeded. Stopping new batch scheduling.")
                break 

            # Note: We can't easily get 'real-time' token usage from async futures 
            # until they finish. This is an 'Estimation' or 'Check after batch' strategy.
            # For strict enforcement, we would update this variable as futures complete.
            
            futures.append(
                workflow.execute_activity(
                    GenerationActivities.generate_and_validate_batch,
                    args=[scenario, schema_name, records_per_batch],
                    # ... options ...
                )
            )
            
            # Simple heuristic estimation to prevent scheduling infinite loops
            # Assuming ~500 tokens per record
            current_token_usage += (records_per_batch * 500)

        # Step 3: Reduce (Aggregation)
        results = await workflow.wait_for_all(futures)
        
        total_valid = 0
        total_invalid = 0
        file_paths = []

        for res in results:
            if res["path"]:
                file_paths.append(res["path"])
                total_valid += res["valid_count"]
            total_invalid += res["invalid_count"]

        # Quality Gate
        total_attempted = total_valid + total_invalid
        quality_score = total_valid / total_attempted if total_attempted > 0 else 0.0

        workflow.logger.info(f"Job Complete. Quality Score: {quality_score:.2f}")

        return {
            "status": "completed" if quality_score > 0.8 else "completed_with_warnings",
            "topic": topic,
            "quality_score": quality_score,
            "total_valid_records": total_valid,
            "discarded_records": total_invalid,
            "output_manifest": file_paths
        }