#!/usr/bin/env bash
set -euo pipefail

: "${APPLICATION_URL:?Set the deployed HTTPS application URL}"
: "${ADMIN_BEARER_TOKEN:?Set a short-lived ADMIN bearer token}"
: "${ADMIN_REASON:?Set the audited reset reason}"
: "${CORPUS_RELEASE:?Set the selected versioned corpus release}"
: "${CONFIRM_RESET:?Set to RESET-MOCK-ENVIRONMENT after operator approval}"

if [[ "$CONFIRM_RESET" != "RESET-MOCK-ENVIRONMENT" ]]; then
  echo "Reset confirmation does not match; no request was sent." >&2
  exit 2
fi

generation="$(date -u +%Y%m%dT%H%M%SZ)"
common_headers=(
  --header "Authorization: Bearer ${ADMIN_BEARER_TOKEN}"
  --header "Content-Type: application/json"
  --header "X-Admin-Tenant: platform"
  --header "X-Admin-Reason: ${ADMIN_REASON}"
)

archive_payload="$(jq -n --arg reason "$ADMIN_REASON" --arg generation "$generation" '{reason:$reason,generation:$generation}')"
curl --fail-with-body --silent --show-error "${common_headers[@]}" \
  --data "$archive_payload" "${APPLICATION_URL}/api/v1/admin/environment/archive" >/dev/null

reset_payload="$(jq -n --arg reason "$ADMIN_REASON" --arg release "$CORPUS_RELEASE" --arg generation "$generation" '{reason:$reason,corpus_release:$release,environment_generation_id:$generation,confirmed:true}')"
curl --fail-with-body --silent --show-error "${common_headers[@]}" \
  --data "$reset_payload" "${APPLICATION_URL}/api/v1/admin/environment/reset"

