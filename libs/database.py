import logging
import os

import psycopg2
from psycopg2.extras import execute_batch, execute_values

from domain.entity.embedding_entity import EmbeddingEntity

logger = logging.getLogger(__name__)


class DatabaseInitializer:
    def __init__(
        self,
        connection_string: str | None = None,
        *,
        host: str | None = None,
        port: str | int | None = None,
        user: str | None = None,
        password: str | None = None,
        dbname: str | None = None,
    ):
        self._connection = None
        self.connection_string = connection_string
        self.connection_kwargs = (
            {
                "host": host,
                "port": port,
                "user": user,
                "password": password,
                "dbname": dbname,
            }
            if connection_string is None
            else None
        )

    def connect(self):
        logger.info("Connecting to database")
        if self.connection_string is not None:
            self._connection = psycopg2.connect(self.connection_string)
        else:
            self._connection = psycopg2.connect(**self.connection_kwargs)
        logger.info("Connected to database")

    def disconnect(self):
        if self._connection:
            self._connection.close()
            self._connection = None

    @classmethod
    def from_env(cls, env: str = ".env"):
        POSTGRES_HOST = os.getenv("POSTGRES_HOST")
        POSTGRES_PORT = os.getenv("POSTGRES_PORT")
        POSTGRES_USER = os.getenv("POSTGRES_USER")
        POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD")
        POSTGRES_DB = os.getenv("POSTGRES_DB")
        if not POSTGRES_HOST or not POSTGRES_PORT or not POSTGRES_USER or not POSTGRES_PASSWORD or not POSTGRES_DB:
            raise ValueError("Environment variables not set")
        return cls(
            host=POSTGRES_HOST,
            port=POSTGRES_PORT,
            user=POSTGRES_USER,
            password=POSTGRES_PASSWORD,
            dbname=POSTGRES_DB,
        )

    @property
    def connection(self):
        if self._connection is None or self._connection.closed:
            self.connect()
        return self._connection

    def ensure_embeddings_table(self) -> None:
        with self.connection.cursor() as cursor:
            try:
                cursor.execute(
                    """
                    CREATE TABLE IF NOT EXISTS embeddings (
                        id BIGSERIAL PRIMARY KEY,
                        text TEXT NOT NULL,
                        chunk_hash TEXT NOT NULL,
                        file_path TEXT NOT NULL,
                        file_name TEXT NOT NULL,
                        file_id BIGINT,
                        organisation_id BIGINT,
                        uploaded_by BIGINT,
                        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                        updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                    )
                    """
                )
                cursor.execute(
                    """
                    CREATE INDEX IF NOT EXISTS embeddings_file_id_idx
                    ON embeddings (file_id)
                    """
                )
                cursor.execute(
                    """
                    CREATE INDEX IF NOT EXISTS embeddings_file_path_idx
                    ON embeddings (file_path)
                    """
                )
                cursor.execute(
                    """
                    CREATE INDEX IF NOT EXISTS embeddings_file_chunk_hash_idx
                    ON embeddings (file_id, chunk_hash)
                    """
                )
                self.connection.commit()
            except Exception:
                self.connection.rollback()
                raise

    def list_embeddings_by_file(self, file_id: int | None, file_path: str) -> list[EmbeddingEntity]:
        where_clause, params = self._file_lookup(file_id=file_id, file_path=file_path)
        with self.connection.cursor() as cursor:
            cursor.execute(
                f"""
                SELECT id, text, chunk_hash, file_path, file_name,
                       file_id, organisation_id, uploaded_by
                FROM embeddings
                WHERE {where_clause}
                ORDER BY id ASC
                """,
                params,
            )
            rows = cursor.fetchall()

        return [
            EmbeddingEntity(
                id=row[0],
                embedding=None,
                text=row[1],
                chunk_hash=row[2],
                chunk_index=None,
                start_offset=None,
                end_offset=None,
                file_path=row[3],
                file_name=row[4],
                file_id=row[5],
                organisation_id=row[6],
                uploaded_by=row[7],
            )
            for row in rows
        ]

    def save_embeddings(self, embeddings: list[EmbeddingEntity]) -> list[EmbeddingEntity]:
        if not embeddings:
            return []
        logger.info("Saving %s embeddings", len(embeddings))
        values = [
            (
                embedding.text,
                embedding.chunk_hash,
                embedding.file_path,
                embedding.file_name,
                embedding.file_id,
                embedding.organisation_id,
                embedding.uploaded_by,
            )
            for embedding in embeddings
        ]
        logger.info("Prepared %s values for insertion", len(values))
        with self.connection.cursor() as cursor:
            try:
                inserted_rows = execute_values(
                    cursor,
                    """
                    INSERT INTO embeddings
                        ( text, chunk_hash, file_path, file_name,
                         file_id, organisation_id, uploaded_by)
                    VALUES %s
                    RETURNING id, chunk_hash
                    """,
                    values,
                    fetch=True
                )
                self.connection.commit()
            except Exception:
                self.connection.rollback()
                raise
        logger.info("Inserted %s embeddings into Postgres", len(inserted_rows))
        inserted_ids_by_hash = {chunk_hash: row_id for row_id, chunk_hash in inserted_rows}

        for embedding in embeddings:
            if embedding.chunk_hash in inserted_ids_by_hash:
                embedding.id = inserted_ids_by_hash[embedding.chunk_hash]
            else:
                logger.warning("Chunk hash %s not found in inserted_ids_by_hash", embedding.chunk_hash)
        logger.info("Updated ids for %s embeddings after insert", len(embeddings))
        return embeddings

    def update_embeddings(self, embeddings: list[EmbeddingEntity]) -> None:
        if not embeddings:
            return

        for embedding in embeddings:
            if embedding.id is None:
                raise ValueError("Cannot update an embedding without an id")

        values = [
            (
                embedding.text,
                embedding.chunk_hash,
                embedding.file_path,
                embedding.file_name,
                embedding.file_id,
                embedding.organisation_id,
                embedding.uploaded_by,
                embedding.id,
            )
            for embedding in embeddings
        ]

        with self.connection.cursor() as cursor:
            try:
                execute_batch(
                    cursor,
                    """
                    UPDATE embeddings
                    SET text = %s, chunk_hash = %s,
                        file_path = %s, file_name = %s, file_id = %s,
                        organisation_id = %s, uploaded_by = %s
                    WHERE id = %s
                    """,
                    values,
                )
                self.connection.commit()
            except Exception:
                self.connection.rollback()
                raise

    def delete_embeddings(self, ids: list[int]) -> None:
        if not ids:
            return

        with self.connection.cursor() as cursor:
            try:
                cursor.execute(
                    "DELETE FROM embeddings WHERE id = ANY(%s)",
                    (ids,),
                )
                self.connection.commit()
            except Exception:
                self.connection.rollback()
                raise

    def delete_embeddings_by_file(self, file_id: int | None, file_path: str) -> list[int]:
        where_clause, params = self._file_lookup(file_id=file_id, file_path=file_path)
        with self.connection.cursor() as cursor:
            try:
                cursor.execute(
                    f"SELECT id FROM embeddings WHERE {where_clause}",
                    params,
                )
                ids = [row[0] for row in cursor.fetchall()]
                if ids:
                    cursor.execute(
                        "DELETE FROM embeddings WHERE id = ANY(%s)",
                        (ids,),
                    )
                self.connection.commit()
            except Exception:
                self.connection.rollback()
                raise

        return ids

    def _file_lookup(self, file_id: int | None, file_path: str) -> tuple[str, tuple[object, ...]]:
        if file_id is not None:
            return "file_id = %s", (file_id,)
        if file_path:
            return "file_path = %s", (file_path,)
        raise ValueError("Either file_id or file_path must be provided")
