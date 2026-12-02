CREATE TABLE IF NOT EXISTS products (
    product_id text PRIMARY KEY,
    category text NOT NULL,
    colour text NOT NULL,
    training_views integer NOT NULL CHECK (training_views >= 0)
);

-- A row is both a request and its eventual recommendation. A non-null
-- product_id also records a view. Only completed transactions are visible.
CREATE TABLE IF NOT EXISTS recommendations (
    seq bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    request_id uuid NOT NULL UNIQUE,
    visitor_id text NOT NULL,
    product_id text REFERENCES products,
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    strategy text NOT NULL CHECK (strategy IN ('popular','item_knn')),
    item_ids text[] NOT NULL
);
CREATE INDEX IF NOT EXISTS rec_visitor_seq ON recommendations (visitor_id, seq DESC);
CREATE INDEX IF NOT EXISTS rec_created ON recommendations (created_at);

CREATE TABLE IF NOT EXISTS popularity_24h (
    product_id text PRIMARY KEY REFERENCES products,
    views integer NOT NULL,
    position integer NOT NULL,
    refreshed_at timestamptz NOT NULL
);

DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'dashboard') THEN
        CREATE ROLE dashboard LOGIN PASSWORD 'dashboard_local';
    END IF;
END $$;
GRANT USAGE ON SCHEMA public TO dashboard;
GRANT SELECT ON products, recommendations, popularity_24h TO dashboard;
