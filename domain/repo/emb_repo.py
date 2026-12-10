from abc import ABC, abstractmethod

from domain.entity.embedding_entity import EmbeddingEntity


class EmbeddingRepository(ABC):
    @abstractmethod
    def list_embeddings_by_file(self, file_id: int | None, file_path: str) -> list[EmbeddingEntity]: ...

    @abstractmethod
    def save_embeddings(self, embedding_entities: list[EmbeddingEntity]) -> list[EmbeddingEntity]: ...

    @abstractmethod
    def update_embeddings(self, embedding_entities: list[EmbeddingEntity]) -> None: ...

    @abstractmethod
    def delete_embeddings(self, ids: list[int]) -> None: ...

    @abstractmethod
    def delete_embeddings_by_file(self, file_id: int | None, file_path: str) -> None: ...
