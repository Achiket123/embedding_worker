from dataclasses import dataclass
from typing import Any
from qdrant_client.models import  PointStruct


@dataclass(slots=True)
class EmbeddingEntity:
    id: int | None
    embedding: Any
    text: str
    chunk_hash: str
    chunk_index: int | None
    start_offset: int | None
    end_offset: int | None
    file_path: str
    file_name: str
    file_id: int | None
    organisation_id: int | None
    uploaded_by: int | None

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "text": self.text,
            "chunk_hash": self.chunk_hash,
            "chunk_index": self.chunk_index,
            "start_offset": self.start_offset,
            "end_offset": self.end_offset,
            "file_path": self.file_path,
            "file_name": self.file_name,
            "file_id": self.file_id,
            "organisation_id": self.organisation_id,
            "uploaded_by": self.uploaded_by,
        }

    def to_point(self) -> PointStruct:
            if self.id is None:
                raise ValueError("EmbeddingEntity.id must be set to create a point")
            return PointStruct(
                id=self.id,
                vector=self.embedding,
                payload=self.to_dict(),
            )
