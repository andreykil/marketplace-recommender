import json
import os
from uuid import UUID, uuid4

from kafka import KafkaProducer

TOPIC = "recommendation-requests"


def producer():
    return KafkaProducer(
        bootstrap_servers=os.environ["KAFKA_BROKERS"],
        acks="all", retries=3, max_in_flight_requests_per_connection=1,
        request_timeout_ms=10000, max_block_ms=10000,
        value_serializer=lambda event: json.dumps(event).encode(),
        key_serializer=lambda visitor: visitor.encode(),
    )


def new_request(visitor_id, product_id=None):
    return {"request_id": str(uuid4()), "visitor_id": visitor_id, "product_id": product_id}


def validate(raw):
    event = json.loads(raw)
    if not isinstance(event, dict):
        raise ValueError("expected an event object")
    request_id = event.get("request_id")
    visitor = event.get("visitor_id")
    if not isinstance(request_id, str):
        raise ValueError("invalid request_id")
    if not isinstance(visitor, str) or not visitor.strip() or len(visitor) > 100 or "\x00" in visitor:
        raise ValueError("invalid visitor_id")
    if "product_id" not in event:
        raise ValueError("missing product_id")
    item = event["product_id"]
    if item is not None and (not isinstance(item, str) or not 1 <= len(item) <= 64 or "\x00" in item):
        raise ValueError("invalid product_id")
    return UUID(request_id), visitor, item
