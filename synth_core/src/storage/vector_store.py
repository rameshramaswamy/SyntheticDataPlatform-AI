# synth_core/src/storage/vector_store.py
from qdrant_client import QdrantClient
from qdrant_client.http import models
from src.config.settings import settings
from src.utils.telemetry import logger

class VectorStore:
    def __init__(self):
        self.client = QdrantClient(host=settings.QDRANT_HOST, port=settings.QDRANT_PORT)
        self.collection_name = "synthetic_data_v1"
        self._ensure_collection()

    def _ensure_collection(self):
        try:
            self.client.get_collection(self.collection_name)
        except Exception:
            # Create collection with 384 dim (standard for MiniLM)
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=models.VectorParams(size=384, distance=models.Distance.COSINE)
            )

    async def upsert_vectors(self, job_id: str, texts: list[str], payloads: list[dict]):
        """
        Placeholder for vector ingestion.
        In Phase 2, this should be triggered via an Event Bus (Kafka/RabbitMQ)
        so it doesn't slow down generation.
        """
        # TODO: Integrate 'sentence-transformers' or 'TEI' here for embedding generation
        pass