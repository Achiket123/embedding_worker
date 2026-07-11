# from sentence_transformers import SentenceTransformer

# from domain.service.embedding_service import EmbeddingService


# class SentenceTransformerEmbeddingService(EmbeddingService):
#     _models: dict[str, SentenceTransformer] = {}

#     def __init__(self, model_name: str) -> None:
#         self._model = self._models.setdefault(model_name, SentenceTransformer(model_name))

#     def generate_embedding(self, text: str) -> list[float]:
#         return self.generate_embeddings([text])[0]

#     def generate_embeddings(self, texts: list[str]) -> list[list[float]]:
#         if not texts:
#             return []
#         return self._model.encode(texts, batch_size=min(len(texts), 32)).tolist()

#     def get_vector_size(self) -> int:
#         return int(self._model.get_embedding_dimension())
