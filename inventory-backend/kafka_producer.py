import os
import json
from kafka import KafkaProducer

KAFKA_SERVER = os.getenv("KAFKA_SERVER", "localhost:9092")
KAFKA_TOPIC = "inventory-events"


def publish_event(event_type, product_id, quantity):
    event = {
        "eventType": event_type,
        "productId": product_id,
        "quantity": quantity
    }

    try:
        producer = KafkaProducer(
            bootstrap_servers=KAFKA_SERVER,
            value_serializer=lambda value: json.dumps(value).encode("utf-8")
        )

        producer.send(KAFKA_TOPIC, value=event)
        producer.flush()
        producer.close()

        print(f"Kafka event sent: {event}")
        return True

    except Exception as error:
        print(f"Kafka unavailable: {error}")
        return False
