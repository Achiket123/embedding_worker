import json
from operator import truediv
import os
from pika import BasicProperties
from libs.rabbit_mq_instance import RabbitMQInstance
from config import load_env

QUEUE_NAME = "job_queue"
DEFAULT_FILE_URL = "https://api.cloudinary.com/v1_1/ddq6nkmcr/image/download?api_key=474281687739581&attachment=true&audit_context=eyJhY3Rvcl90eXBlIjoidXNlciIsImFjdG9yX2lkIjoiOGU1Y2EyMWJmOWUwYzI0Nzc5YzczZjZhOTc3YmVjZDEiLCJ1c2VyX2V4dGVybmFsX2lkIjoiNjY0Zjk4OTU4ZTJlYWUzYTQwODExZGY0NzNhZjhkIiwidXNlcl9jdXN0b21faWQiOiJhY2hpa2V0a3VtYStnaXRodWJAZ21haWwuY29tIiwiY29tcG9uZW50IjoiY29uc29sZSJ9&public_id=attention-is-all-you-need_n09tgq&signature=496b4878bc08b3a10695ae0e76a420477434fb89&source=ml&target_filename=attention-is-all-you-need_n09tgq&timestamp=1784978927&type=upload"
DEFAULT_FILE_NAME = "attention-is-all-you-need_n09tgq.pdf"


def _build_job_payload() -> dict:
    return {
        "action": os.getenv("EMBEDDING_TEST_ACTION", "create"),
        "file_path": os.getenv("EMBEDDING_TEST_FILE_URL", DEFAULT_FILE_URL),
        "file_name": os.getenv("EMBEDDING_TEST_FILE_NAME", DEFAULT_FILE_NAME),
        "file_type": os.getenv("EMBEDDING_TEST_FILE_TYPE", "text/plain"),
        "status": os.getenv("EMBEDDING_TEST_STATUS", "queued"),
        "file_id": int(os.getenv("EMBEDDING_TEST_FILE_ID", "999001")),
        "organisation_id": int(os.getenv("EMBEDDING_TEST_ORGANISATION_ID", "1")),
        "uploaded_by": int(os.getenv("EMBEDDING_TEST_UPLOADED_BY", "1")),
    }


def main() -> None:


    load_env()
    rabbitmq = RabbitMQInstance.from_env()
    if rabbitmq is None:
        raise SystemExit("RabbitMQ configuration is missing")

    job_payload = _build_job_payload()

    with rabbitmq:
        for _ in range(1):
            channel = rabbitmq.get_channel()
            if channel is None:
                raise SystemExit("Failed to open RabbitMQ channel")

            channel.queue_declare(queue=QUEUE_NAME, durable=True)
            channel.basic_publish(
                exchange="",
                routing_key=QUEUE_NAME,
                body=json.dumps(job_payload).encode("utf-8"),
                properties=BasicProperties(delivery_mode=2),
            )

            print(f"Queued job on {QUEUE_NAME}:")
            print(json.dumps(job_payload, indent=2))


if __name__ == "__main__":
    main()
