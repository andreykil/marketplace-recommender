"""Measure throughput from submission to visibility of the last result in PostgreSQL."""
import time
from uuid import uuid4

from app.events import TOPIC, new_request, producer
from app.storage import connect


def main():
    visitor = "bench-" + uuid4().hex[:12]
    broker = producer()
    try:
        with connect() as db:
            db.autocommit = True
            products = [r[0] for r in db.execute("SELECT product_id FROM products ORDER BY product_id LIMIT 20")]
            events = [new_request(visitor, products[i % len(products)]) for i in range(200)]
            broker.partitions_for(TOPIC)
            start = time.monotonic()
            for event in events:
                broker.send(TOPIC, key=visitor, value=event)
            broker.flush(timeout=30)
            while time.monotonic() - start < 90:
                count = db.execute("SELECT count(*) FROM recommendations WHERE visitor_id = %s",
                                   (visitor,)).fetchone()[0]
                if count == len(events):
                    elapsed = time.monotonic() - start
                    print(f"{count} events / {elapsed:.3f} sec = {count / elapsed:.1f} events/sec")
                    return
                time.sleep(0.02)
            raise TimeoutError(f"{count} of {len(events)} results ready")
    finally:
        broker.close()


if __name__ == "__main__":
    main()
