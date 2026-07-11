#!/usr/bin/env bash
set -euo pipefail

for directory in infra/bootstrap infra/terraform; do
  terraform -chdir="$directory" fmt -check -recursive
  terraform -chdir="$directory" init -backend=false
  terraform -chdir="$directory" validate
done

