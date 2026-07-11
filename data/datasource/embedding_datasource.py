from abc import ABC, abstractmethod

from domain.entity.embedding_entity import EmbeddingEntity
from libs.database import DatabaseInitializer
from libs.qdrant import QdrantInitializer
import logging
logger = logging.getLogger(__name__)

class EmbeddingDatasource(ABC):
    def __init__(self, vector_db: QdrantInitializer, database: DatabaseInitializer):
        self.vector_db = vector_db
        self.database = database

    @abstractmethod
    def list_embeddings_by_file(self, file_id: int | None, file_path: str) -> list[EmbeddingEntity]: ...

    @abstractmethod
    def save_embeddings(self, embeddings: list[EmbeddingEntity]) -> list[EmbeddingEntity]: ...

    @abstractmethod
    def update_embeddings(self, embeddings: list[EmbeddingEntity]) -> None: ...

    @abstractmethod
    def delete_embeddings(self, ids: list[int]) -> None: ...

    @abstractmethod
    def delete_embeddings_by_file(self, file_id: int | None, file_path: str) -> None: ...


class EmbeddingDatasourceImpl(EmbeddingDatasource):
    def __init__(self, vector_db: QdrantInitializer, database: DatabaseInitializer):
        super().__init__(vector_db, database)

    def list_embeddings_by_file(self, file_id: int | None, file_path: str) -> list[EmbeddingEntity]:
        return self.database.list_embeddings_by_file(file_id=file_id, file_path=file_path)

    def save_embeddings(self, embeddings: list[EmbeddingEntity]) -> list[EmbeddingEntity]:
        if not embeddings:
            return []

        saved_embeddings = self.database.save_embeddings(embeddings=embeddings)
        self.vector_db.upsert_embeddings(saved_embeddings)
        return saved_embeddings

    def update_embeddings(self, embeddings: list[EmbeddingEntity]) -> None:
        if not embeddings:
            return

        self.database.update_embeddings(embeddings=embeddings)
        self.vector_db.upsert_embeddings(embeddings)

    def delete_embeddings(self, ids: list[int]) -> None:
        if not ids:
            return

        self.database.delete_embeddings(ids=ids)
        self.vector_db.delete_embeddings(ids=ids)

    def delete_embeddings_by_file(self, file_id: int | None, file_path: str) -> None:
        ids = self.database.delete_embeddings_by_file(file_id=file_id, file_path=file_path)
        if ids:
            self.vector_db.delete_embeddings(ids=ids)
