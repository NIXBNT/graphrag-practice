#!/usr/bin/env bash
set -euo pipefail

: "${AWS_REGION:?AWS_REGION is required}"
: "${IMAGE_TAG:?IMAGE_TAG is required}"

account_id="$(aws sts get-caller-identity --query Account --output text)"
registry="${account_id}.dkr.ecr.${AWS_REGION}.amazonaws.com"
prefix="${registry}/governed-evidence-poc"

push_if_missing() {
  local repository="$1"
  local context="$2"
  local dockerfile="$3"
  shift 3
  if aws ecr describe-images --repository-name "governed-evidence-poc/${repository}" --image-ids imageTag="${IMAGE_TAG}" >/dev/null 2>&1; then
    echo "Image ${repository}:${IMAGE_TAG} already exists; immutable tag retained."
    return
  fi
  # ECR repositories are immutable. A provenance attestation is pushed as a
  # second manifest under the same tag on some Docker versions, which ECR
  # correctly rejects. Publish a single deployable manifest here.
  docker build --platform linux/amd64 --provenance=false "$@" --file "$dockerfile" --tag "${prefix}/${repository}:${IMAGE_TAG}" "$context"
  docker push "${prefix}/${repository}:${IMAGE_TAG}"
}

push_if_missing api . platform/Dockerfile.api
push_if_missing worker . platform/Dockerfile.worker
push_if_missing web web web/Dockerfile \
  --build-arg NEXT_PUBLIC_AUTH_MODE=cognito \
  --build-arg NEXT_PUBLIC_DEMO_FALLBACK=false
