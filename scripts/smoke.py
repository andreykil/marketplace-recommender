"""Exercise the same event contract as Streamlit against running Kafka and PostgreSQL."""
import time
from uuid import uuid4

from app.events import TOPIC, new_request, producer
from app.storage import connect


def main():
    visitor = "smoke-" + uuid4().hex[:12]
    broker = producer()
    try:
        with connect() as db:
            db.autocommit = True

            def submit(event):
                broker.send(TOPIC, key=visitor, value=event).get(timeout=15)

            def result(event):
                deadline = time.monotonic() + 30
                while time.monotonic() < deadline:
                    row = db.execute(
                        "SELECT strategy, item_ids FROM recommendations WHERE request_id = %s",
                        (event["request_id"],),
                    ).fetchone()
                    if row:
                        return row
                    time.sleep(0.1)
                raise TimeoutError(event["request_id"])

            first = new_request(visitor)
            submit(first)
            strategy, cold = result(first)
            assert strategy == "popular" and len(set(cold)) == 10
            click = new_request(visitor, cold[0])
            submit(click)
            submit(click)
            barrier = new_request(visitor)
            submit(barrier)
            strategy, personal = result(barrier)
            assert strategy == "item_knn" and len(set(personal)) == 10 and cold[0] not in personal
            assert result(click)[1] == personal
            assert db.execute("SELECT count(*) FROM recommendations WHERE visitor_id = %s",
                              (visitor,)).fetchone()[0] == 3
            print(f"OK: {visitor}, popular → {cold[0]} → item_knn, 10 unique items, duplicate ignored.")
    finally:
        broker.close()


if __name__ == "__main__":
    main()
