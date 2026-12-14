import logging

from config import load_env
from data.datasource.embedding_datasource import EmbeddingDatasourceImpl
from data.datasource.job_datasource import JobDatasourceImpl
from data.repo.emb_repo_impl import EmbeddingRepositoryImpl
from data.repo.job_repo_impl import JobRepoImpl
from data.service import FastEmbedEmbeddingService
from domain.usecase.emb_usecase import DeleteEmbeddingUsecase
from domain.usecase.emb_usecase import GenerateEmbeddingUsecase
from domain.usecase.emb_usecase import UpdateEmbeddingUsecase
from libs.database import DatabaseInitializer
from libs.qdrant import QdrantInitializer
from libs.rabbit_mq_instance import RabbitMQInstance

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
    force=True,
)

logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)
logging.getLogger("pika").setLevel(logging.WARNING)

logger = logging.getLogger(__name__)

def main():
    load_env()
    logger.info("Starting embedding worker")

    rabbitmq = RabbitMQInstance.from_env()
    if rabbitmq is None:
        logger.error("Failed to connect to RabbitMQ from environment")
        return

    database = DatabaseInitializer.from_env()
    if database is None:
        logger.error("Failed to connect to Database from environment")
        return

    vector_db = QdrantInitializer.from_env()
    if vector_db is None:
        logger.error("Failed to connect to Qdrant from environment")
        return

    vector_db.connect()
    try:
        database.connect()
        database.ensure_embeddings_table()
        logger.info("Connected to Qdrant and Database")

        sentence_transformer_embedding_service = FastEmbedEmbeddingService(model_name="sentence-transformers/all-MiniLM-L6-v2")

        vector_db.ensure_collection(
            vector_size=sentence_transformer_embedding_service.get_vector_size()
        )

        embedding_repo_datasource = EmbeddingDatasourceImpl(database=database, vector_db=vector_db)
        embedding_repo = EmbeddingRepositoryImpl(embedding_repo_datasource)

        delete_embedding_usecase = DeleteEmbeddingUsecase(embedding_repo)
        generate_embedding_usecase = GenerateEmbeddingUsecase(embedding_repo, sentence_transformer_embedding_service)
        update_embedding_usecase = UpdateEmbeddingUsecase(embedding_repo, sentence_transformer_embedding_service)
        with rabbitmq:
            job_datasource_impl = JobDatasourceImpl(
                rabbitmq,
                delete_embedding_usecase,
                generate_embedding_usecase,
                update_embedding_usecase,
            )
            job_repo = JobRepoImpl(job_datasource_impl)
            logger.info("Beginning job consumption on queue=job_queue")
            job_repo.consume("job_queue")
    finally:
        database.disconnect()
        vector_db.disconnect()


if __name__ == "__main__":
    main()
