from synth_core.src.storage.vector_store import VectorStore
from synth_logic.config.settings import logic_settings
from sentence_transformers import SentenceTransformer
from async_lru import alru_cache # Needs: pip install async-lru
import logging

logger = logging.getLogger("rag_retriever")

class ContextRetriever:
    def __init__(self):
        # OPTIMIZATION: Load model only if RAG is enabled to save Worker memory
        if logic_settings.ENABLE_RAG:
            self.encoder = SentenceTransformer(logic_settings.DEFAULT_EMBEDDING_MODEL)
            self.vector_store = VectorStore()
        else:
            self.encoder = None

    @alru_cache(maxsize=100) # OPTIMIZATION: Cache context for frequent topics
    async def get_context(self, topic: str) -> str:
        if not logic_settings.ENABLE_RAG or not self.encoder:
            return ""

        try:
            # Run blocking CPU encoding in a thread to keep Event Loop free
            import asyncio
            loop = asyncio.get_running_loop()
            query_vector = await loop.run_in_executor(None, self.encoder.encode, topic)
            query_vector = query_vector.tolist()

            results = await self.vector_store.search(query_vector)

            if not results:
                return f"Standard domain knowledge for {topic}."

            return "\n".join([r.payload['text'] for r in results])

        except Exception as e:
            logger.error(f"RAG Error: {e}")
            return ""