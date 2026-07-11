#!/usr/bin/env bash
set -euo pipefail

usage() {
  echo "Usage: $0 <openai|neo4j> <local-json-file>" >&2
  exit 2
}

[[ $# -eq 2 ]] || usage
kind="$1"
secret_file="$2"
[[ "$kind" == "openai" || "$kind" == "neo4j" ]] || usage
[[ -f "$secret_file" ]] || { echo "Secret input file does not exist." >&2; exit 2; }

permissions="$(stat -f '%Lp' "$secret_file" 2>/dev/null || stat -c '%a' "$secret_file")"
if [[ "$permissions" != "600" ]]; then
  echo "Secret input must have mode 600; refusing to read it." >&2
  exit 2
fi

secret_arn="$(terraform -chdir=infra/terraform output -raw "${kind}_secret_arn")"
aws secretsmanager put-secret-value --secret-id "$secret_arn" --secret-string "file://${secret_file}" >/dev/null
echo "Secret version registered without printing its value. Delete the local file from secure storage when appropriate."

