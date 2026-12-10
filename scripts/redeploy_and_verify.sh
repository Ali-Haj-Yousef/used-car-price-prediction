#!/usr/bin/env bash
# Restart production on its current image so it reloads the champion alias,
# then wait until the live app serves the expected model version and smoke
# test it.
#
#   scripts/redeploy_and_verify.sh <expected_model_version>
#
# Needs RENDER_DEPLOY_HOOK, PRODUCTION_URL and GITHUB_REPOSITORY.
set -euo pipefail

EXPECTED="${1:?usage: redeploy_and_verify.sh <expected_model_version>}"
: "${RENDER_DEPLOY_HOOK:?RENDER_DEPLOY_HOOK is not set}"
: "${PRODUCTION_URL:?PRODUCTION_URL is not set}"
URL="${PRODUCTION_URL%/}"

model_info() { curl -fsS --max-time 60 "${URL}/model-info" 2>/dev/null || true; }

# Keep the code that is live now: redeploy the image of its commit.
commit="$(model_info | jq -r '.commit // empty')"
hook="$RENDER_DEPLOY_HOOK"
if [[ -n "$commit" && "$commit" != "unknown" && -n "${GITHUB_REPOSITORY:-}" ]]; then
  image="ghcr.io/${GITHUB_REPOSITORY,,}:${commit}"
  hook="${hook}&imgURL=$(python3 -c 'import sys, urllib.parse; print(urllib.parse.quote(sys.argv[1], safe=""))' "$image")"
  echo "Redeploying the current image $image"
else
  echo "Live commit unknown; redeploying the service's default image"
fi
curl -fsS -X POST "$hook" -o /dev/null -w "Render responded HTTP %{http_code}\n"

echo "Waiting for ${URL} to serve model version ${EXPECTED} ..."
deadline=$((SECONDS + 900))
until [[ "$(model_info | jq -r '.model_version // empty')" == "$EXPECTED" ]]; do
  if (( SECONDS >= deadline )); then
    echo "::error::Production did not start serving model version ${EXPECTED} within 15 minutes."
    exit 1
  fi
  sleep 15
done
echo "Production serves model version ${EXPECTED}"

bash "$(dirname "$0")/smoke_test.sh" "$URL" "$EXPECTED" 300
