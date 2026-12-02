import json
import logging
import os

from kafka import KafkaConsumer

from app.events import TOPIC, validate
from app.ranking import recommend
from app.storage import ROOT, connect

log = logging.getLogger("recommendations")


def process(db, event, similarities, catalog):
    request_id, visitor, item = event
    if item is not None and item not in catalog:
        raise ValueError(f"unknown product {item!r}")
    with db.transaction(), db.cursor() as cur:
        cur.execute(
            """INSERT INTO recommendations (request_id, visitor_id, product_id, strategy, item_ids)
               VALUES (%s, %s, %s, 'popular', '{}') ON CONFLICT (request_id) DO NOTHING
               RETURNING seq""", (request_id, visitor, item),
        )
        if cur.fetchone() is None:
            return
        cur.execute(
            """SELECT product_id FROM recommendations
               WHERE visitor_id = %s AND product_id IS NOT NULL
               GROUP BY product_id ORDER BY max(seq) DESC""", (visitor,),
        )
        history = [row[0] for row in cur.fetchall()]
        cur.execute("SELECT product_id FROM popularity_24h ORDER BY position")
        items, strategy = recommend(history, similarities, [row[0] for row in cur], 10)
        cur.execute("UPDATE recommendations SET strategy = %s, item_ids = %s WHERE request_id = %s",
                    (strategy, items, request_id))


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    logging.getLogger("kafka").setLevel(logging.WARNING)
    similarities = json.loads((ROOT / "model/item_knn.json").read_text())
    catalog = {row["id"] for row in json.loads((ROOT / "model/catalog.json").read_text())}
    consumer = KafkaConsumer(
        TOPIC, bootstrap_servers=os.environ["KAFKA_BROKERS"], group_id="item-knn-v1",
        auto_offset_reset="earliest", enable_auto_commit=False,
        max_poll_records=1,
    )
    log.info("Loaded model for %d products; consuming %s", len(catalog), TOPIC)
    try:
        with connect() as db:
            for msg in consumer:
                try:
                    process(db, validate(msg.value or b""), similarities, catalog)
                except (ValueError, UnicodeError) as error:
                    log.warning("Invalid event in partition %s at offset %s: %s", msg.partition, msg.offset, error)
                # With a one-record poll only this record has been yielded.
                consumer.commit()
    finally:
        consumer.close()


if __name__ == "__main__":
    main()
