import logging

from pika import PlainCredentials, ConnectionParameters, BlockingConnection, exceptions
import os
logger = logging.getLogger(__name__)

class RabbitMQInstance:
    _instance = None
    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self, host, port, username, password):
        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.connection = None
    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    def connect(self):
        retries = 0
        while retries < 10:
            try:
                credentials = PlainCredentials(self.username, self.password)  # pyright: ignore[reportArgumentType]
                parameters = ConnectionParameters(host=self.host, port=self.port, credentials=credentials)  # pyright: ignore[reportArgumentType]
                self.connection = BlockingConnection(parameters)
                logger.info("Connected to RabbitMQ")
                return
            except exceptions.AMQPConnectionError as e:
                retries += 1
                logger.warning(
                    "Failed to connect to RabbitMQ on attempt %s/10: %s",
                    retries,
                    e,
                )
        logger.error("Exceeded maximum number of RabbitMQ connection retries")

    def close(self):
        if self.is_connected():
            self.connection.close()
        self.connection = None

    def is_connected(self):
        return self.connection is not None and self.connection.is_open


    def get_channel(self):
        if self.is_connected():
            return self.connection.channel()  # pyright: ignore[reportOptionalMemberAccess]

        return None

    @classmethod
    def from_env(cls):
        try:
            host = os.getenv("RABBITMQ_HOST")
            port = int(os.getenv("RABBITMQ_PORT"))  # pyright: ignore[reportArgumentType]
            username = os.getenv("RABBITMQ_USER")
            password = os.getenv("RABBITMQ_PASSWORD")
            return cls(host, port, username, password)
        except Exception as e:
            logger.exception("Failed to load RabbitMQ configuration from environment: %s", e)
            return None
