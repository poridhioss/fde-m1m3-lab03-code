#!/usr/bin/env bash
# Reproduce the cache-evict scenario: warm a small set of cart keys, then flood
# Redis with junk to push them out under the LRU policy. POST /checkout for a
# warmed user_id will then return 500 because the cart key is gone.
set -e

echo "Flushing redis..."
docker compose exec -T redis redis-cli FLUSHALL >/dev/null

echo "Warming cart keys for user_id 1..50..."
for i in $(seq 1 50); do
  docker compose exec -T redis redis-cli SET "cart:$i" "{\"items\":[\"sku-$i\"]}" >/dev/null
done

echo "Flooding redis with junk to force eviction..."
for i in $(seq 1 5000); do
  PAYLOAD=$(printf 'x%.0s' {1..20000})
  docker compose exec -T redis redis-cli SET "junk:$i" "$PAYLOAD" >/dev/null
done

echo "Done. POST /checkout for user_id 1..50 should now return 500 intermittently."
echo "Try: curl -X POST http://localhost:8000/checkout -H 'Content-Type: application/json' -d '{\"user_id\": 1, \"total_cents\": 5000}'"
