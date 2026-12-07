#!/usr/bin/env bash
# Usage: bash scripts/smoke.sh <ticket-service URL> <validation-service URL>
# Example: bash scripts/smoke.sh http://localhost:8000 http://localhost:8001
set -e
TICKET=$1
VALID=$2

echo "1) health"
curl -sf "$TICKET/health"; echo
curl -sf "$VALID/health"; echo

echo "2) create a ticket"
CODE=$(curl -sf -X POST "$TICKET/tickets" -H "Content-Type: application/json" \
  -d '{"passenger_name":"Smoke","origin":"A","destination":"B"}' | sed -E 's/.*"code":"([^"]+)".*/\1/')
echo "code = $CODE"

echo "3) first scan must be VALID"
curl -sf -X POST "$VALID/validate" -H "Content-Type: application/json" -d "{\"code\":\"$CODE\"}" | grep -q VALID

echo "4) second scan must be ALREADY_USED"
curl -sf -X POST "$VALID/validate" -H "Content-Type: application/json" -d "{\"code\":\"$CODE\"}" | grep -q ALREADY_USED

echo "SMOKE OK"