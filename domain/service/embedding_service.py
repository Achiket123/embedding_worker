from abc import ABC, abstractmethod


class EmbeddingService(ABC):
    @abstractmethod
    def generate_embedding(self, text: str) -> list[float]:...

    @abstractmethod
    def generate_embeddings(self, texts: list[str]) -> list[list[float]]:...

    @abstractmethod
    def get_vector_size(self) -> int:...
