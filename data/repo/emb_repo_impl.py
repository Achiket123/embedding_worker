from data.datasource.embedding_datasource import EmbeddingDatasource
from domain.entity.embedding_entity import EmbeddingEntity
from domain.repo.emb_repo import EmbeddingRepository


class EmbeddingRepositoryImpl(EmbeddingRepository):
    def __init__(self, embedding_datasource: EmbeddingDatasource):
        self.embedding_datasource = embedding_datasource

    def list_embeddings_by_file(self, file_id: int | None, file_path: str) -> list[EmbeddingEntity]:
        return self.embedding_datasource.list_embeddings_by_file(file_id, file_path)

    def save_embeddings(self, embedding_entities: list[EmbeddingEntity]) -> list[EmbeddingEntity]:
        return self.embedding_datasource.save_embeddings(embedding_entities)

    def update_embeddings(self, embedding_entities: list[EmbeddingEntity]) -> None:
        self.embedding_datasource.update_embeddings(embedding_entities)

    def delete_embeddings(self, ids: list[int]) -> None:
        self.embedding_datasource.delete_embeddings(ids)

    def delete_embeddings_by_file(self, file_id: int | None, file_path: str) -> None:
        self.embedding_datasource.delete_embeddings_by_file(file_id, file_path)
