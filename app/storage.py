import json
import os
from pathlib import Path

import psycopg

ROOT = Path(__file__).resolve().parents[1]


def connect():
    return psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=5)


def initialize():
    catalog = json.loads((ROOT / "model/catalog.json").read_text())
    with connect() as db, db.cursor() as cur:
        cur.execute((ROOT / "sql/schema.sql").read_text())
        cur.executemany(
            """INSERT INTO products VALUES (%(id)s, %(category)s, %(colour)s, %(views)s)
               ON CONFLICT (product_id) DO UPDATE SET category = excluded.category,
               colour = excluded.colour, training_views = excluded.training_views""",
            catalog,
        )
        cur.execute((ROOT / "sql/refresh_popularity.sql").read_text())


if __name__ == "__main__":
    initialize()
