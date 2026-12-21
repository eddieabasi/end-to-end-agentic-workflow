#!/usr/bin/env bash
set -euo pipefail

BASE_URL="${BASE_URL:-http://127.0.0.1:8080}"
API_KEY="${API_KEY:-local-dev-key}"

curl -sS "${BASE_URL}/health"
echo
curl -sS -X POST "${BASE_URL}/campaigns" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: ${API_KEY}" \
  -H "X-Request-Id: sample-northstar" \
  --data @"$(dirname "$0")/../data/sample_campaign.json"
echo
