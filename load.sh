#!/usr/bin/env bash
# Background traffic so /metrics has non-zero counters during investigation.
while true; do
  curl -s http://localhost:8000/orders > /dev/null
  curl -s http://localhost:8000/health > /dev/null
  sleep 0.5
done
