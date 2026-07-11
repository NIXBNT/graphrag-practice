#!/usr/bin/env bash
set -euo pipefail

: "${APPLICATION_URL:?Set the deployed HTTPS application URL}"
: "${ADMIN_BEARER_TOKEN:?Set a short-lived ADMIN bearer token}"
: "${TENANT_ID:?Set the tenant context carried by X-Tenant-ID}"
: "${RESET_IDEMPOTENCY_KEY:?Set a unique, replay-safe Idempotency-Key (include change ticket and corpus release)}"
: "${ADMIN_REASON:?Set the operator-approved reset reason/change ticket}"
: "${CORPUS_RELEASE:?Set the selected versioned corpus release}"
: "${CONFIRM_RESET:?Set exactly to RESET MOCK ENVIRONMENT after operator approval}"

if [[ "$CONFIRM_RESET" != "RESET MOCK ENVIRONMENT" ]]; then
  echo "Reset confirmation does not match the exact required phrase; no request was sent." >&2
  exit 2
fi

if [[ "$APPLICATION_URL" != https://* && "${ALLOW_INSECURE_LOCAL_RESET:-false}" != "true" ]]; then
  echo "Reset requires an HTTPS application URL." >&2
  exit 2
fi

for header_value in "$TENANT_ID" "$RESET_IDEMPOTENCY_KEY" "$ADMIN_REASON" "$CORPUS_RELEASE"; do
  if [[ "$header_value" == *$'\n'* || "$header_value" == *$'\r'* ]]; then
    echo "Reset header values must not contain newlines." >&2
    exit 2
  fi
done

if (( ${#RESET_IDEMPOTENCY_KEY} > 200 )); then
  echo "RESET_IDEMPOTENCY_KEY must be at most 200 characters." >&2
  exit 2
fi

response_file="$(mktemp)"
headers_file="$(mktemp)"
trap 'rm -f "$response_file" "$headers_file"' EXIT

# ADMIN_REASON and CORPUS_RELEASE are forwarded as operational metadata. The
# current durable API contract persists RESET_IDEMPOTENCY_KEY on the reset job,
# so include the approved change ticket and corpus release in that key.
if ! http_code="$(curl \
  --fail-with-body \
  --silent \
  --show-error \
  --request POST \
  --dump-header "$headers_file" \
  --output "$response_file" \
  --write-out '%{http_code}' \
  --header "Authorization: Bearer ${ADMIN_BEARER_TOKEN}" \
  --header "Content-Type: application/json" \
  --header "X-Tenant-ID: ${TENANT_ID}" \
  --header "Idempotency-Key: ${RESET_IDEMPOTENCY_KEY}" \
  --header "X-Admin-Reason: ${ADMIN_REASON}" \
  --header "X-Corpus-Release: ${CORPUS_RELEASE}" \
  --data '{"confirmation":"RESET MOCK ENVIRONMENT"}' \
  "${APPLICATION_URL%/}/api/v1/admin/environment-reset"
)"; then
  echo "Environment reset request failed; inspect the correlated API audit/log metadata." >&2
  jq -r '.error.message // empty' "$response_file" >&2 2>/dev/null || true
  exit 1
fi

if [[ "$http_code" != "202" ]]; then
  echo "Environment reset returned unexpected HTTP status ${http_code}." >&2
  exit 1
fi

if ! jq -e '
  .kind == "environment_reset" and
  .status == "completed" and
  .progress == 100 and
  (.result.archived_generation_id | type == "string") and
  (.result.archive_hash | type == "string") and
  (.result.environment_generation_id | type == "string")
' "$response_file" >/dev/null; then
  echo "Reset response was accepted but did not report synchronous completion; keep maintenance active." >&2
  exit 1
fi

correlation_id="$(awk 'tolower($1) == "x-correlation-id:" {gsub("\r", "", $2); print $2}' "$headers_file" | tail -1)"
jq -r --arg correlation_id "$correlation_id" '
  "Reset completed.",
  "job_id=\(.id)",
  "archived_generation_id=\(.result.archived_generation_id)",
  "environment_generation_id=\(.result.environment_generation_id)",
  "archive_hash=\(.result.archive_hash)",
  "correlation_id=\($correlation_id)"
' "$response_file"
