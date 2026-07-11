from domain.entity.embedding_entity import EmbeddingEntity


class EmbeddingDto(EmbeddingEntity):
    def __init__(
        self,
        id: int,
        embedding: bytes,
        text: str,
        chunk_hash: str,
        file_path: str,
        file_name: str,
        file_id: int,
        organisation_id: int,
        uploaded_by: int,
        chunk_index: int | None = None,
        start_offset: int | None = None,
        end_offset: int | None = None,
    ):
        super().__init__(
            id=id,
            embedding=embedding,
            text=text,
            chunk_hash=chunk_hash,
            chunk_index=chunk_index,
            start_offset=start_offset,
            end_offset=end_offset,
            file_path=file_path,
            file_name=file_name,
            file_id=file_id,
            organisation_id=organisation_id,
            uploaded_by=uploaded_by,
        )


    def to_dict(self):
        return {
            "embedding": self.embedding,
            "text": self.text,
            "file_path": self.file_path,
            "file_name": self.file_name,
            "file_id": self.file_id,
            "chunk_hash": self.chunk_hash,
            "chunk_index": self.chunk_index,
            "start_offset": self.start_offset,
            "end_offset": self.end_offset,
            "organisation_id": self.organisation_id,
            "uploaded_by": self.uploaded_by,
        }
