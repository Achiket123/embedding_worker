import json
from operator import truediv
import os
from pika import BasicProperties
from libs.rabbit_mq_instance import RabbitMQInstance
from config import load_env

QUEUE_NAME = "job_queue"
DEFAULT_FILE_URL = "https://api.cloudinary.com/v1_1/ddq6nkmcr/raw/download?api_key=931452632333212&attachment=true&public_id=long-doc_vpyjym.txt&signature=7f960a1096b34d86bc91838cda8174e092829ae2&source=ml&target_filename=long-doc_vpyjym_txt&timestamp=1783780316&type=upload"
DEFAULT_FILE_NAME = "long-doc_vpyjym.txt"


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
