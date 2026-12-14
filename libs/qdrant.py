import logging
import os

from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointIdsList, VectorParams

from domain.entity.embedding_entity import EmbeddingEntity

logger = logging.getLogger(__name__)

class QdrantInitializer:
    def __init__(
        self,
        COLLECTION_NAME: str | None = None,
        QDRANT_API_KEY: str | None = None,
        QDRANT_HOST: str | None = None,
        QDRANT_HTTPS: str | None = None,
        QDRANT_PORT: str | None = None,
    ):
        self._client = None
        self.COLLECTION_NAME = COLLECTION_NAME
        self.QDRANT_API_KEY = QDRANT_API_KEY
        self.QDRANT_HOST = QDRANT_HOST
        self.QDRANT_HTTPS = QDRANT_HTTPS
        self.QDRANT_PORT = QDRANT_PORT

    def connect(self):
        logger.info("Connecting to Qdrant host=%s port=%s", self.QDRANT_HOST, self.QDRANT_PORT)

        scheme = "https" if str(self.QDRANT_HTTPS).lower() == "true" else "http"
        url = f"{scheme}://{self.QDRANT_HOST}:{self.QDRANT_PORT}"
        self._client = QdrantClient(url=url, api_key=self.QDRANT_API_KEY)
        logger.info("Connected to Qdrant collection=%s", self.COLLECTION_NAME)

    def disconnect(self):
        if self._client:
            self._client.close()
            self._client = None

    @property
    def client(self):
        return self._client

    @classmethod
    def from_env(cls):
        QDRANT_HOST = os.getenv("QDRANT_HOST")
        if not QDRANT_HOST or not QDRANT_HOST.strip():
            raise ValueError("QDRANT_HOST environment variable is not set")
        QDRANT_PORT = os.getenv("QDRANT_PORT", "6333")
        QDRANT_API_KEY = os.getenv("QDRANT_API_KEY")
        QDRANT_HTTPS = os.getenv("QDRANT_HTTPS", "false")
        QDRANT_COLLECTION = os.getenv("QDRANT_COLLECTION", "embeddings")
        return cls(
            QDRANT_API_KEY=QDRANT_API_KEY,
            QDRANT_HOST=QDRANT_HOST,
            QDRANT_HTTPS=QDRANT_HTTPS,
            QDRANT_PORT=QDRANT_PORT,
            COLLECTION_NAME=QDRANT_COLLECTION,
        )

    def _require_client(self) -> QdrantClient:
        if self.client is None:
            raise RuntimeError("Qdrant client is not connected")
        return self.client

    def ensure_collection(self, vector_size: int, distance: Distance = Distance.COSINE):
        client = self._require_client()
        if not client.collection_exists(self.COLLECTION_NAME):
            logger.info("Creating Qdrant collection=%s vector_size=%s distance=%s", self.COLLECTION_NAME, vector_size, distance)
            client.create_collection(
                collection_name=self.COLLECTION_NAME,
                vectors_config=VectorParams(size=vector_size, distance=distance),
            )
            return

        logger.info("Qdrant collection already exists: %s", self.COLLECTION_NAME)

    def upsert_embeddings(self, embeddings: list[EmbeddingEntity]) -> None:
        if not embeddings:
            logger.info("No embeddings to upsert")
            return

        self._require_client().upsert(
            collection_name=self.COLLECTION_NAME,
            points=[embedding.to_point() for embedding in embeddings],
        )
        logger.info("Upserted %s embeddings to Qdrant", len(embeddings))

    def update_payload_only(self, embedding_id: int, payload: dict):
        self._require_client().set_payload(
            collection_name=self.COLLECTION_NAME,
            payload=payload,
            points=[embedding_id],
        )

    def delete_embeddings(self, ids: list[int]) -> None:
        if not ids:
            return

        self._require_client().delete(
            collection_name=self.COLLECTION_NAME,
            points_selector=PointIdsList(points=ids),
        )
