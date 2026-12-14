from abc import ABC, abstractmethod
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
import logging
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import urlopen
from xml.etree import ElementTree
from zipfile import BadZipFile
from zipfile import ZipFile

from domain.entity.embedding_entity import EmbeddingEntity
from domain.entity.job_entity import JobEntity
from domain.repo.emb_repo import EmbeddingRepository
from domain.service.embedding_service import EmbeddingService

logger = logging.getLogger(__name__)
_DOWNLOAD_TIMEOUT_SECONDS = 30


@dataclass(slots=True)
class ChunkSlice:
    text: str
    chunk_hash: str
    chunk_index: int
    start_offset: int
    end_offset: int


def _normalize_text(text: str) -> str:
    return text.strip()


def _read_file_bytes(file_path: str) -> bytes:
    parsed = urlparse(file_path)
    is_remote_file = parsed.scheme in {"http", "https"}

    if is_remote_file:
        logger.info("Downloading remote file for embedding file_path=%s", file_path)
        with urlopen(file_path, timeout=_DOWNLOAD_TIMEOUT_SECONDS) as response:
            raw_content = response.read()
        logger.info("Downloaded %s bytes from remote file_path=%s", len(raw_content), file_path)
        return raw_content

    raw_content = Path(file_path).read_bytes()
    return raw_content


def _infer_file_kind(file_path: str, file_name: str, file_type: str) -> str:
    normalized_file_type = (file_type or "").lower()
    normalized_name = (file_name or Path(urlparse(file_path).path).name).lower()
    suffix = Path(normalized_name).suffix.lower()

    if "pdf" in normalized_file_type or suffix == ".pdf":
        return "pdf"
    if (
        "wordprocessingml.document" in normalized_file_type
        or "application/vnd.openxmlformats-officedocument.wordprocessingml.document" in normalized_file_type
        or suffix == ".docx"
    ):
        return "docx"
    if "markdown" in normalized_file_type or suffix == ".md":
        return "markdown"
    if normalized_file_type.startswith("text/") or suffix in {".txt", ".text"}:
        return "text"

    return "text"


def _decode_text_bytes(raw_content: bytes) -> str:
    try:
        return raw_content.decode("utf-8")
    except UnicodeDecodeError:
        return raw_content.decode("utf-8", errors="ignore")


def _extract_pdf_text(raw_content: bytes) -> str:
    from pypdf import PdfReader

    reader = PdfReader(BytesIO(raw_content))
    page_texts = [page.extract_text() or "" for page in reader.pages]
    return "\n\n".join(text.strip() for text in page_texts if text.strip())


def _extract_docx_text(raw_content: bytes) -> str:
    try:
        with ZipFile(BytesIO(raw_content)) as archive:
            document_xml = archive.read("word/document.xml")
        root = ElementTree.fromstring(document_xml)
    except (BadZipFile, KeyError, ElementTree.ParseError) as exc:
        raise ValueError("Invalid DOCX file content") from exc
    namespaces = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}

    paragraphs: list[str] = []
    for paragraph in root.findall(".//w:p", namespaces):
        runs = [node.text or "" for node in paragraph.findall(".//w:t", namespaces)]
        text = "".join(runs).strip()
        if text:
            paragraphs.append(text)

    return "\n\n".join(paragraphs)


def _chunk_texts(text: str, chunk_size: int = 1000, overlap: int = 200) -> list[ChunkSlice]:
    normalized_text = _normalize_text(text)
    if not normalized_text:
        return []

    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than zero")
    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap must be between 0 and chunk_size - 1")

    chunks: list[ChunkSlice] = []
    step = chunk_size - overlap
    start = 0
    chunk_index = 0

    while start < len(normalized_text):
        end = min(start + chunk_size, len(normalized_text))
        chunk_text = normalized_text[start:end].strip()
        if chunk_text:
            chunks.append(
                ChunkSlice(
                    text=chunk_text,
                    chunk_hash=_chunk_hash(chunk_text),
                    chunk_index=chunk_index,
                    start_offset=start,
                    end_offset=end,
                )
            )
            chunk_index += 1
        if end == len(normalized_text):
            break
        start += step

    return chunks


def _read_file_content(file_path: str, file_name: str, file_type: str) -> str:
    raw_content = _read_file_bytes(file_path)
    file_kind = _infer_file_kind(file_path=file_path, file_name=file_name, file_type=file_type)
    logger.info("Resolved file kind=%s file_name=%s file_path=%s", file_kind, file_name, file_path)

    if file_kind == "pdf":
        text = _extract_pdf_text(raw_content)
        return text
    if file_kind == "docx":
        text = _extract_docx_text(raw_content)
        return text

    text = _decode_text_bytes(raw_content)
    return text


def _chunk_hash(chunk: str) -> str:
    return sha256(chunk.encode("utf-8")).hexdigest()


def _build_embedding_entity(job: JobEntity, chunk: ChunkSlice, embedding: list[float], embedding_id: int | None = None) -> EmbeddingEntity:
    return EmbeddingEntity(
        id=embedding_id,
        embedding=embedding,
        text=chunk.text,
        chunk_hash=chunk.chunk_hash,
        chunk_index=chunk.chunk_index,
        start_offset=chunk.start_offset,
        end_offset=chunk.end_offset,
        file_path=job.file_path,
        file_name=job.file_name,
        file_id=job.file_id,
        organisation_id=job.organisation_id,
        uploaded_by=job.uploaded_by,
    )


def _validate_file_identity(job: JobEntity) -> None:
    if job.file_id is None and not job.file_path:
        raise ValueError("Job payload must include file_id or file_path")


class EmbeddingUsecase(ABC):
    @abstractmethod
    def handle(self, job: JobEntity): ...


class _FileEmbeddingSyncUsecase(EmbeddingUsecase):
    def __init__(
        self,
        embedding_repo: EmbeddingRepository,
        embedding_service: EmbeddingService,
    ):
        self.embedding_repo = embedding_repo
        self.embedding_service = embedding_service

    def handle(self, job: JobEntity):
        if self.embedding_repo is None or self.embedding_service is None:
            raise RuntimeError(f"{self.__class__.__name__} dependencies are not wired")

        _validate_file_identity(job)
        if not job.file_path:
            raise ValueError("Job payload must include file_path to generate embeddings")
        logger.info(
            "Starting embedding sync action=%s file_id=%s file_name=%s file_path=%s",
            job.action,
            job.file_id,
            job.file_name,
            job.file_path,
        )

        file_content = _read_file_content(
            file_path=job.file_path,
            file_name=job.file_name,
            file_type=job.file_type,
        )
        chunks = _chunk_texts(file_content)
        if not chunks:
            raise ValueError(f"No text content available to embed for file_path={job.file_path}")
        logger.info("Prepared %s chunks for action=%s file_id=%s", len(chunks), job.action, job.file_id)

        existing_embeddings = self.embedding_repo.list_embeddings_by_file(
            file_id=job.file_id,
            file_path=job.file_path,
        )
        logger.info("Found %s existing embeddings for file_id=%s", len(existing_embeddings), job.file_id)
        existing_by_hash = {embedding.chunk_hash: embedding for embedding in existing_embeddings}
        current_chunk_hashes = {chunk.chunk_hash for chunk in chunks}

        chunks_to_insert = [chunk for chunk in chunks if chunk.chunk_hash not in existing_by_hash]
        stale_ids = [
            embedding.id
            for embedding in existing_embeddings
            if embedding.chunk_hash not in current_chunk_hashes
            and embedding.id is not None
        ]
        logger.info(
            "Embedding sync plan file_id=%s inserts=%s deletes=%s unchanged=%s",
            job.file_id,
            len(chunks_to_insert),
            len(stale_ids),
            len(chunks) - len(chunks_to_insert),
        )

        if chunks_to_insert:
            logger.info("Generating %s new embeddings for file_id=%s", len(chunks_to_insert), job.file_id)
            embeddings = self.embedding_service.generate_embeddings([chunk.text for chunk in chunks_to_insert])
            new_entities = [
                _build_embedding_entity(job=job, chunk=chunk, embedding=embedding)
                for chunk, embedding in zip(chunks_to_insert, embeddings)
            ]
            self.embedding_repo.save_embeddings(new_entities)
            logger.info("Saved %s new embeddings for file_id=%s", len(new_entities), job.file_id)
        else:
            logger.info("No new embeddings required for file_id=%s", job.file_id)

        if stale_ids:
            self.embedding_repo.delete_embeddings(stale_ids)
            logger.info("Deleted %s stale embeddings for file_id=%s", len(stale_ids), job.file_id)
        else:
            logger.info("No stale embeddings to delete for file_id=%s", job.file_id)

        logger.info("Finished embedding sync action=%s file_id=%s", job.action, job.file_id)


class GenerateEmbeddingUsecase(_FileEmbeddingSyncUsecase):...


class UpdateEmbeddingUsecase(_FileEmbeddingSyncUsecase):...


class DeleteEmbeddingUsecase(EmbeddingUsecase):
    def __init__(self, embedding_repo: EmbeddingRepository):
        self.embedding_repo = embedding_repo

    def handle(self, job: JobEntity):
        if self.embedding_repo is None:
            raise RuntimeError("DeleteEmbeddingUsecase dependencies are not wired")

        _validate_file_identity(job)
        logger.info(
            "Deleting embeddings by file action=%s file_id=%s file_path=%s",
            job.action,
            job.file_id,
            job.file_path,
        )
        self.embedding_repo.delete_embeddings_by_file(file_id=job.file_id, file_path=job.file_path)
