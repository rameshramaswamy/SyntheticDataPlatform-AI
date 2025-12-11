import json
import random
from typing import List, Dict, Tuple
from synth_core.src.inference.engine import AsyncInferenceEngine
from synth_safety.config.settings import safety_settings
import logging

logger = logging.getLogger("quality_critic")

class DataQualityCritic:
    def __init__(self):
        self.engine = AsyncInferenceEngine()

    def _fails_deterministic_gates(self, row: Dict) -> str:
        """
        OPTIMIZATION: Cheap heuristics to reject garbage data.
        Returns reason if failed, else None.
        """
        # Convert row to string representation for analysis
        text_content = " ".join([str(v) for v in row.values() if isinstance(v, str)])
        
        # Gate 1: Length Check (Too short = likely hallucination/error)
        if len(text_content) < 10:
            return "Too Short"

        # Gate 2: Repetition/Gibberish Check
        # A simple entropy check or compression ratio
        # If 'unique words / total words' is low, it's repetitive
        words = text_content.split()
        if len(words) > 5:
            unique_ratio = len(set(words)) / len(words)
            if unique_ratio < 0.3: # e.g., "account account account"
                return "High Repetition"

        # Gate 3: Readability (Optional, depending on domain)
        # If it's meant to be professional text, grade level shouldn't be 0
        try:
            if textstat.flesch_reading_ease(text_content) < -100:
                return "Unreadable/Gibberish"
        except:
            pass

        return None
    
    async def evaluate_dataset(self, topic: str, data: List[Dict]) -> Tuple[List[Dict], Dict]:
        """
        Enterprise Evaluation Strategy:
        1. Sampling: Select subset of rows.
        2. Batched Inference: Evaluate N rows at once.
        3. Statistical Projection: Estimate overall quality.
        """

        # 1. Deterministic Filtering (Pre-LLM)
        pre_filtered_sample = []
        deterministic_rejects = 0
        
        for row in sample_data:
            fail_reason = self._fails_deterministic_gates(row)
            if fail_reason:
                deterministic_rejects += 1
                # Log this specific failure logic?
            else:
                pre_filtered_sample.append(row)

        if not pre_filtered_sample:
             return [], {"status": "rejected_pre_filter", "reason": "All rows failed deterministic gates"}
        total_count = len(data)
        
        # 1. Determine Sample Size
        if total_count < 100:
            sample_data = data
            indices = list(range(total_count))
        else:
            sample_size = int(total_count * safety_settings.CRITIC_SAMPLING_RATE)
            indices = random.sample(range(total_count), sample_size)
            sample_data = [data[i] for i in indices]

        logger.info(f"Evaluating sample of {len(sample_data)}/{total_count} rows.")

        # 2. Batched Evaluation
        batch_size = safety_settings.CRITIC_BATCH_SIZE
        passed_indices = set()
        discard_reasons = []

        # Process in chunks
        for i in range(0, len(sample_data), batch_size):
            batch_chunk = sample_data[i : i + batch_size]
            batch_scores = await self._judge_batch_chunk(topic, batch_chunk)
            
            # Map back to original data
            current_indices = indices[i : i + batch_size]
            
            for local_idx, (score, reason) in enumerate(batch_scores):
                if score >= safety_settings.MIN_QUALITY_SCORE:
                    passed_indices.add(current_indices[local_idx])
                else:
                    discard_reasons.append(reason)

        # 3. Filtering & Reporting
        # In SQC, if sample quality is high, we assume the whole batch is decent.
        # But here, we strictly filter the sampled ones and pass the rest (optimistic) 
        # or reject the whole batch if sample failure rate > Threshold.
        
        # Enterprise Logic: If failure rate > 20%, reject entire dataset.
        failure_rate = len(discard_reasons) / len(sample_data) if sample_data else 0
        
        if failure_rate > 0.20:
             logger.warning(f"❌ Batch Rejected. Failure Rate: {failure_rate:.2%}")
             return [], {"status": "rejected", "failure_rate": failure_rate}

        # Return the original data, minus the specific rows we KNOW failed in the sample
        # (We assume the unsampled rows are okay if the failure rate was low)
        final_dataset = [
            row for i, row in enumerate(data) 
            if i not in indices or i in passed_indices # Keep if not sampled OR (sampled AND passed)
        ]

        report = {
            "status": "approved",
            "total_evaluated": len(sample_data),
            "failure_rate": failure_rate,
            "avg_score": "N/A", # Calculated in detailed reports
            "top_issues": discard_reasons[:5]
        }
        
        return final_dataset, report

    async def _judge_batch_chunk(self, topic: str, rows: List[Dict]) -> List[Tuple[int, str]]:
        """
        Sends multiple rows to LLM in one prompt.
        Expects a JSON List output.
        """
        # Optimized Schema for List Output
        batch_schema = {
            "type": "object",
            "properties": {
                "evaluations": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "index": {"type": "integer"},
                            "score": {"type": "integer"},
                            "reason": {"type": "string"}
                        },
                        "required": ["score", "reason"]
                    }
                }
            },
            "required": ["evaluations"]
        }

        # Compact representation of rows to save tokens
        rows_text = "\n".join([f"ID {i}: {json.dumps(r)}" for i, r in enumerate(rows)])

        prompt = f"""
        Evaluate these {len(rows)} data rows for topic '{topic}'.
        Criteria: Realism, Consistency.
        
        Rows:
        {rows_text}
        
        Return a JSON object with a list of evaluations. Use the ID provided.
        """

        try:
            result = await self.engine.generate(
                prompt, 
                system_prompt="Data Auditor",
                json_schema=batch_schema
            )
            parsed = json.loads(result['content'])
            evals = parsed.get("evaluations", [])
            
            # Map by index (list order should match, but use index to be safe)
            results = [(1, "Missing")] * len(rows)
            for e in evals:
                idx = e.get("index", 0)
                if 0 <= idx < len(rows):
                    results[idx] = (e.get("score", 1), e.get("reason", "Unknown"))
            
            return results

        except Exception as e:
            logger.error(f"Batch Judge Error: {e}")
            # Fail open or closed? Here fail closed (mark all as bad)
            return [(1, "Judge Error")] * len(rows)