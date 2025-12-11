from temporalio import activity
from synth_logic.src.prompting.evol_instruct import PromptEvolver
from synth_logic.src.schemas.registry import SchemaRegistry
from synth_logic.src.validation.semantic import SemanticValidator
from synth_core.src.inference.engine import AsyncInferenceEngine
from synth_logic.src.rag.retriever import ContextRetriever
from synth_core.src.storage.blob_store import BlobStore
import json
import uuid
import pandas as pd
import io
from synth_logic.src.prompting.personas import SystemPromptManager

class GenerationActivities:
    def __init__(self):
        self.evolver = PromptEvolver()
        self.engine = AsyncInferenceEngine()
        self.storage = BlobStore()
        self.retriever = ContextRetriever() 

    @activity.defn
    async def generate_and_validate_batch(self, scenario: str, schema_name: str, batch_size: int) -> dict:

        # 1. RAG: Retrieve Domain Context
        # Fetch real-world rules/facts about this specific scenario from Vector DB
        # e.g., if scenario is "Mortgage Application", retrieve "Current Interest Rates & KYC Rules"
        rag_context = await self.retriever.get_context(scenario)

        # 1. Get Optimized Schema
        json_schema_def = SchemaRegistry.get_optimized_json_schema(schema_name)
        list_schema = {
            "type": "object", 
            "properties": {"items": {"type": "array", "items": json_schema_def}},
            "required": ["items"]
        }

        # 1.1. Prompt Construction
        # Combine Persona + RAG Context + Instruction
        base_system_prompt = SystemPromptManager.get_diverse_prompt(domain=schema_name)
        
        # Inject the retrieved context into the system prompt
        full_system_prompt = f"""
        {base_system_prompt}
        
        DOMAIN KNOWLEDGE / CONTEXT RULES:
        {rag_context}
        
        Use the above context to ensure data realism.
        """

        # 2. Initial Generation
        prompt = f"Generate {batch_size} records for: {scenario}."
        result = await self.engine.generate(
            prompt, 
            system_prompt=full_system_prompt,
            json_schema=list_schema
        )
        
        raw_data = json.loads(result['content']).get("items", [])
        
        # 3. Validation
        valid_data, invalid_data = await SemanticValidator.validate_batch(schema_name, raw_data)

        # 4. OPTIMIZATION: Self-Healing / Retry Logic
        # If we have invalid rows and it's worth fixing (e.g., > 2 invalid)
        if len(invalid_data) > 2:
            activity.logger.info(f"Attempting self-healing for {len(invalid_data)} records.")
            
            # Extract distinct reasons to feed back to LLM
            reasons = list(set([item['reason'] for item in invalid_data]))
            retry_prompt = f"""
            The previous generation had errors: {', '.join(reasons)}.
            Regenerate {len(invalid_data)} records for '{scenario}' strictly avoiding these errors.
            """
            diverse_system_prompt = SystemPromptManager.get_diverse_prompt(domain="Banking")
            retry_result = await self.engine.generate(
                retry_prompt,
                system_prompt=diverse_system_prompt,
                json_schema=list_schema
            )
            
            fixed_data = json.loads(retry_result['content']).get("items", [])
            fixed_valid, _ = await SemanticValidator.validate_batch(schema_name, fixed_data)
            
            # Merge fixed data
            valid_data.extend(fixed_valid)
            activity.logger.info(f"Self-healing recovered {len(fixed_valid)} records.")

        # 5. OPTIMIZATION: Persistence as Parquet
        job_id = str(uuid.uuid4())
        
        if valid_data:
            # Convert to DataFrame
            df = pd.DataFrame(valid_data)
            
            # Serialize to Parquet Buffer (In-Memory)
            parquet_buffer = io.BytesIO()
            df.to_parquet(parquet_buffer, index=False, engine='pyarrow', compression='snappy')
            parquet_bytes = parquet_buffer.getvalue()
            
            # Upload Parquet
            key = f"synthetic/{schema_name}/{job_id}.parquet"
            path = await self.storage.save_bytes_async(key, parquet_bytes, "application/vnd.apache.parquet")
        else:
            path = None

        return {
            "path": path,
            "format": "parquet", # Metadata update
            "valid_count": len(valid_data),
            "invalid_count": (batch_size - len(valid_data)),
            "scenario": scenario
        }
    
    # Ensure evolve_prompts is also present
    @activity.defn
    async def evolve_prompts(self, topic: str, count: int) -> list[str]:
        return await self.evolver.evolve_prompt(topic, count)