from fastembed import TextEmbedding

from domain.service.embedding_service import EmbeddingService


class FastEmbedEmbeddingService(EmbeddingService):
    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2"):
        self._model = TextEmbedding(model_name=model_name)
        self._vector_size = 384  # MiniLM-L6-v2 output dim

    def generate_embedding(self, text: str) -> list[float]:
        return next(self._model.embed([text])).tolist()

    def generate_embeddings(self, texts: list[str]) -> list[list[float]]:
        return [vec.tolist() for vec in self._model.embed(texts)]

    def get_vector_size(self) -> int:
        return self._vector_size
