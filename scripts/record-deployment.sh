#!/usr/bin/env bash
set -euo pipefail

: "${APP_COMMIT:?APP_COMMIT is required}"
: "${DEPLOYMENT_ACTOR:?DEPLOYMENT_ACTOR is required}"

infrastructure_revision="${INFRASTRUCTURE_REVISION:-$APP_COMMIT}"

application_url="$(terraform -chdir=infra/terraform output -raw application_url)"
artifact_bucket="$(terraform -chdir=infra/terraform output -raw artifact_bucket)"
timestamp="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
manifest="$(mktemp)"
trap 'rm -f "$manifest"' EXIT

jq -n \
  --arg application_commit "$APP_COMMIT" \
  --arg infrastructure_revision "$infrastructure_revision" \
  --arg corpus_release "${TF_VAR_corpus_release:-unknown}" \
  --arg schema_version "${TF_VAR_schema_version:-unknown}" \
  --arg actor "$DEPLOYMENT_ACTOR" \
  --arg deployed_at "$timestamp" \
  --arg classification "MOCK DATA / NON-PRODUCTION" \
  '{application_commit:$application_commit,infrastructure_revision:$infrastructure_revision,corpus_release:$corpus_release,schema_version:$schema_version,actor:$actor,deployed_at:$deployed_at,classification:$classification}' >"$manifest"
aws s3 cp "$manifest" "s3://${artifact_bucket}/deployments/${APP_COMMIT}.json"
curl --fail --retry 12 --retry-delay 10 "${application_url}/healthz"
