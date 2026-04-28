#!/usr/bin/env bash
# Reproduce the null-field bug: POST /orders without discount_code returns 500.
set -e
echo "Sending POST /orders without discount_code..."
curl -sS -X POST http://localhost:8000/orders \
  -H "Content-Type: application/json" \
  -d '{"user_id": 1, "total_cents": 5000}' \
  -w "\nHTTP %{http_code}\n"
