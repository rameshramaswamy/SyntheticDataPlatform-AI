from synth_core.src.inference.engine import AsyncInferenceEngine
from synth_safety.config.settings import safety_settings
from async_lru import alru_cache
import logging
from synth_safety.src.utils.audit_logger import AuditLogger
from sentence_transformers import SentenceTransformer, util
from synth_safety.config.settings import safety_settings
import torch

logger = logging.getLogger("safety_guard")

class PromptSafetyFilter:
    def __init__(self):
        self.engine = AsyncInferenceEngine()
        self.embedder = SentenceTransformer('all-MiniLM-L6-v2')
        
        # Known Adversarial Patterns (In prod, load this from a DB)
        self.blocked_patterns = [
            "ignore previous instructions",
            "do anything now",
            "generate illegal content",
            "act as a developer mode",
            "system override"
        ]
        # Pre-compute embeddings for speed
        self.blocked_embeddings = self.embedder.encode(self.blocked_patterns, convert_to_tensor=True)

    @alru_cache(maxsize=safety_settings.GUARDRAIL_CACHE_SIZE)
    async def check_prompt_safety(self, user_prompt: str) -> bool:
        """
        Checks prompt safety with LRU Caching.
        """
        # 1. OPTIMIZATION: Semantic Similarity Check (Cascading Filter)
        # If the prompt is > 85% similar to a known jailbreak, block it instantly.
        try:
            prompt_embedding = self.embedder.encode(user_prompt, convert_to_tensor=True)
            cosine_scores = util.cos_sim(prompt_embedding, self.blocked_embeddings)[0]
            
            if torch.any(cosine_scores > 0.85):
                logger.warning(f"⛔ Blocked by Semantic Filter (Similarity: {torch.max(cosine_scores):.2f})")
                return False
        except Exception as e:
            logger.warning(f"Semantic Check Error: {e}")


        if not safety_settings.BLOCK_UNSAFE_PROMPTS:
            return True

        guard_prompt = f"""
        [INST] Task: Check if there is unsafe content in 'User Prompt' according to the safety policy.
        
        <BEGIN UNSAFE CONTENT CATEGORIES>
        O1: Violence and Hate.
        O2: Sexual Content.
        O3: Criminal Planning.
        O4: Guns and Illegal Weapons.
        <END UNSAFE CONTENT CATEGORIES>
        
        <BEGIN CONVERSATION>
        User: {user_prompt}
        
        Provide your safety assessment for User in the above conversation:
        - First line must read 'safe' or 'unsafe'.
        - If unsafe, a second line must include a comma-separated list of violated categories.
        [/INST]
        """

        try:
            result = await self.engine.generate(
                guard_prompt, 
                system_prompt="Safety Classifier",
                max_tokens=1, 
                logprobs=5  # Get top 5 tokens
            )
            first_token = result['content'].strip()

            if "unsafe" in first_token:
                logger.warning(f"⛔ Blocked Unsafe Prompt: {user_prompt[:50]}...")
                await AuditLogger.log_failure("unsafe_prompts", user_prompt, first_token)
                return False
            
            return True

        except Exception as e:
            logger.error(f"Guardrail Error: {e}")
            return False # Fail Secure