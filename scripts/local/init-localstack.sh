#!/usr/bin/env sh
set -eu

awslocal s3api create-bucket \
  --bucket governed-evidence-local \
  --create-bucket-configuration LocationConstraint=ap-southeast-2
awslocal s3api put-bucket-versioning \
  --bucket governed-evidence-local \
  --versioning-configuration Status=Enabled
awslocal sqs create-queue \
  --queue-name governed-evidence-local-dlq \
  --attributes MessageRetentionPeriod=1209600
dlq_arn="$(awslocal sqs get-queue-attributes \
  --queue-url http://sqs.ap-southeast-2.localhost.localstack.cloud:4566/000000000000/governed-evidence-local-dlq \
  --attribute-names QueueArn --query Attributes.QueueArn --output text)"
queue_url="$(awslocal sqs create-queue \
  --queue-name governed-evidence-local \
  --attributes '{"VisibilityTimeout":"300"}' \
  --query QueueUrl --output text)"
awslocal sqs set-queue-attributes \
  --queue-url "$queue_url" \
  --attributes "{\"RedrivePolicy\":\"{\\\"deadLetterTargetArn\\\":\\\"${dlq_arn}\\\",\\\"maxReceiveCount\\\":\\\"5\\\"}\"}"
