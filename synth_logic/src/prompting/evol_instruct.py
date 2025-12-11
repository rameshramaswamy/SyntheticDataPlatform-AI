from synth_core.src.inference.engine import AsyncInferenceEngine 
from synth_core.src.storage.vector_store import VectorStore      
import json

class PromptEvolver:
    def __init__(self):
        self.engine = AsyncInferenceEngine()
        self.vector_store = VectorStore()

    async def evolve_prompt(self, base_topic: str, num_variations: int = 5) -> list[str]:
        """
        Uses LLM to mutate the base topic into complex scenarios.
        Step 1: RAG Retrieval (Context)
        Step 2: Evol-Instruct Generation
        """
        # 1. RAG: Fetch domain context (e.g., "Banking regulations")
        # In a real run, this queries Qdrant.
        context = "Banking data must adhere to KYC and AML regulations." 
        
        # 2. Evol-Instruct Prompt
        system_prompt = "You are an expert synthetic data generator. Your goal is to create diverse, complex scenarios for training AI."
        
        evol_prompt = f"""
        I need to generate a dataset about: '{base_topic}'.
        Context: {context}
        
        Create {num_variations} distinct, complex scenarios based on this topic.
        Techniques to use:
        1. Add constraints (e.g., "high risk customer").
        2. Change persona (e.g., "elderly user").
        3. Edge cases (e.g., "negative balance").
        
        Return the output as a JSON list of strings.
        """
        
        # Force JSON list output
        schema = {
            "type": "object",
            "properties": {
                "scenarios": {"type": "array", "items": {"type": "string"}}
            }
        }

        result = await self.engine.generate(evol_prompt, system_prompt, json_schema=schema)
        
        try:
            data = json.loads(result['content'])
            return data.get("scenarios", [])
        except Exception:
            # Fallback if JSON parsing fails (unlikely with guided_json)
            return [f"{base_topic} - Variation {i}" for i in range(num_variations)]