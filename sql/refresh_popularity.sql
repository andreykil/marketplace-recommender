-- A single statement publishes a complete snapshot, including zero-view items.
WITH counts AS (
    SELECT product_id, count(*)::integer AS views
    FROM recommendations
    WHERE product_id IS NOT NULL AND created_at >= now() - interval '24 hours'
      AND created_at <= now()
    GROUP BY product_id
), ranked AS (
    SELECT p.product_id, coalesce(c.views, 0) AS views,
           row_number() OVER (
               ORDER BY coalesce(c.views, 0) DESC, p.training_views DESC, p.product_id
           ) AS position
    FROM products p LEFT JOIN counts c USING (product_id)
)
INSERT INTO popularity_24h (product_id, views, position, refreshed_at)
SELECT product_id, views, position, now() FROM ranked
ON CONFLICT (product_id) DO UPDATE SET
    views = excluded.views, position = excluded.position, refreshed_at = excluded.refreshed_at;
