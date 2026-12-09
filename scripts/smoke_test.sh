#!/usr/bin/env bash
# HTTP smoke test for a running app (local container, staging or production).
#
#   scripts/smoke_test.sh <base_url> [expected_model_version] [timeout_seconds]
#
# Waits for /health, then checks /model-info, a real /predict call and that
# the web UI is served. Exits non-zero on the first failure.
set -euo pipefail

BASE_URL="${1:?usage: smoke_test.sh <base_url> [expected_version] [timeout_s]}"
BASE_URL="${BASE_URL%/}"
EXPECTED_VERSION="${2:-}"
TIMEOUT="${3:-180}"

fail() { echo "SMOKE TEST FAILED: $*" >&2; exit 1; }

echo "Waiting up to ${TIMEOUT}s for ${BASE_URL}/health ..."
deadline=$((SECONDS + TIMEOUT))
until curl -fsS --max-time 5 "${BASE_URL}/health" >/dev/null 2>&1; do
  (( SECONDS < deadline )) || fail "/health did not return 200 within ${TIMEOUT}s"
  sleep 3
done
echo "OK  /health is ready"

info="$(curl -fsS --max-time 10 "${BASE_URL}/model-info")" || fail "/model-info request failed"
version="$(jq -r '.model_version' <<<"$info")"
[[ "$(jq -r '.model_name' <<<"$info")" == "used-car-price-model" ]] || fail "unexpected model_name: $info"
if [[ -n "$EXPECTED_VERSION" && "$version" != "$EXPECTED_VERSION" ]]; then
  fail "/model-info reports version '$version', expected '$EXPECTED_VERSION'"
fi
echo "OK  /model-info -> version ${version}"

payload='{
  "Levy": "765", "Manufacturer": "TOYOTA", "Model": "Camry", "Prod. year": 2018,
  "Category": "Sedan", "Leather interior": "Yes", "Fuel type": "Petrol",
  "Engine volume": "2.5", "Mileage": "120000 km", "Cylinders": 4,
  "Gear box type": "Automatic", "Drive wheels": "Front", "Doors": "04-May",
  "Wheel": "Left wheel", "Color": "Black", "Airbags": 8
}'
result="$(curl -fsS --max-time 30 -X POST "${BASE_URL}/predict" \
  -H 'Content-Type: application/json' -d "$payload")" || fail "/predict request failed"
jq -e '(.predicted_price | type == "number") and .predicted_price >= 0
       and .currency == "USD" and .model_name == "used-car-price-model"' \
  <<<"$result" >/dev/null || fail "unexpected /predict response: $result"
[[ "$(jq -r '.model_version' <<<"$result")" == "$version" ]] \
  || fail "/predict used version $(jq -r '.model_version' <<<"$result"), /model-info says $version"
echo "OK  /predict -> $(jq -r '.predicted_price' <<<"$result") USD (version ${version})"

status="$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 -X POST "${BASE_URL}/predict" \
  -H 'Content-Type: application/json' -d '{"Manufacturer": "TOYOTA"}')"
[[ "$status" == "422" ]] || fail "invalid /predict input returned HTTP $status, expected 422"
echo "OK  invalid input rejected with 422"

curl -fsS --max-time 10 "${BASE_URL}/" | grep -q '<div id="root">' || fail "web UI not served at /"
echo "OK  web UI served at /"

echo "Smoke test passed."
