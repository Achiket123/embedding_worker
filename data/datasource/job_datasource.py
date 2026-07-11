
from abc import ABC, abstractmethod
import json

import logging
from domain.entity.job_entity import JobEntity
from domain.usecase.emb_usecase import EmbeddingUsecase
from libs.rabbit_mq_instance import RabbitMQInstance

logger = logging.getLogger(__name__)
class JobDatasource(ABC):
    def __init__(self, rabbitmq: RabbitMQInstance, delete_embedding_usecase: EmbeddingUsecase, generate_embedding_usecase: EmbeddingUsecase, update_embedding_usecase: EmbeddingUsecase):
        self.rabbitmq = rabbitmq
        self.delete_embedding_usecase = delete_embedding_usecase
        self.generate_embedding_usecase = generate_embedding_usecase
        self.update_embedding_usecase = update_embedding_usecase
    @abstractmethod
    def consume(self, channel_name: str):...
    @abstractmethod
    def on_message(self, channel, method, properties, body):...


class JobDatasourceImpl(JobDatasource):
    def __init__(self, rabbitmq: RabbitMQInstance, delete_embedding_usecase: EmbeddingUsecase, generate_embedding_usecase: EmbeddingUsecase, update_embedding_usecase: EmbeddingUsecase):
        super().__init__(rabbitmq, delete_embedding_usecase, generate_embedding_usecase, update_embedding_usecase)

    def consume(self, channel_name: str):
        channel = self.rabbitmq.get_channel()
        if channel is not None:
            logger.info("Starting RabbitMQ consumer for queue=%s", channel_name)
            channel.queue_declare(queue=channel_name, durable=True)
            channel.basic_consume(queue=channel_name, auto_ack=True, on_message_callback=self.on_message)
            channel.start_consuming()
            return

        logger.error("Cannot start RabbitMQ consumer because no channel is available")

    def on_message(self, channel, method, properties, body):
        delivery_tag = getattr(method, "delivery_tag", None)
        try:
            data = body.decode("utf-8")
            logger.info("Received RabbitMQ message delivery_tag=%s", delivery_tag)
            job = JobEntity.from_map(json.loads(data))
            logger.info("Processing job action=%s file_id=%s file_path=%s", job.action, job.file_id, job.file_path)
            match job.action:
                case "update":
                    self.update_embedding_usecase.handle(job)
                case "delete":
                    self.delete_embedding_usecase.handle(job)
                case "create":
                    self.generate_embedding_usecase.handle(job)
                case _:
                    logger.warning("Received unsupported job action=%s", job.action)
                    return
            logger.info("Completed job action=%s file_id=%s file_path=%s", job.action, job.file_id, job.file_path)
        except Exception:
            logger.exception("Failed to process RabbitMQ message delivery_tag=%s", delivery_tag)
