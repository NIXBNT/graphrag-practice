#!/usr/bin/env bash
set -euo pipefail

: "${AWS_PROFILE:?Use a named temporary/SSO profile}"
: "${EXPECTED_AWS_ACCOUNT_ID:?Set the explicitly approved account ID}"
: "${STATE_BUCKET_NAME:?Set a globally unique state bucket name}"
: "${GITHUB_REPOSITORY:?Set owner/repository}"
: "${BOOTSTRAP_APPROVED:?Set to yes-after-human-approval only after cost/IAM review}"

if [[ "$BOOTSTRAP_APPROVED" != "yes-after-human-approval" ]]; then
  echo "Bootstrap is blocked pending explicit operator approval." >&2
  exit 2
fi

actual_account="$(aws --profile "$AWS_PROFILE" --region ap-southeast-2 sts get-caller-identity --query Account --output text)"
if [[ "$actual_account" != "$EXPECTED_AWS_ACCOUNT_ID" ]]; then
  echo "AWS account mismatch; refusing bootstrap." >&2
  exit 2
fi

terraform -chdir=infra/bootstrap init
terraform -chdir=infra/bootstrap plan \
  -var="aws_profile=${AWS_PROFILE}" \
  -var="state_bucket_name=${STATE_BUCKET_NAME}" \
  -var="github_repository=${GITHUB_REPOSITORY}" \
  -out=tfplan
terraform -chdir=infra/bootstrap apply tfplan

