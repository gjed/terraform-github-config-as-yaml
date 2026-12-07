#!/usr/bin/env bash
# Renders config/ into the gitignored config.rendered/ with the real billing email.
#
# GitHub rejects a billing_email that is not a verified billing contact of the
# organization (422), and this repository is public, so the address is never
# committed: config/config.yml carries a placeholder and E2E_BILLING_EMAIL
# supplies the value. Terraform reads config.rendered/ through var.config_path.
#
# Never prints the value, so it is safe to run where logs are public.
set -euo pipefail

cd "$(dirname "$0")"

placeholder='__E2E_BILLING_EMAIL__'
valid_email='^[^[:space:]"\\]+@[^[:space:]"\\]+$'

if [ -z "${E2E_BILLING_EMAIL:-}" ]; then
  echo "Error: E2E_BILLING_EMAIL is not set. Set it to a verified billing contact of the test organization (see README.md)." >&2
  exit 1
fi
if [[ ! "${E2E_BILLING_EMAIL}" =~ ${valid_email} ]]; then
  echo "Error: E2E_BILLING_EMAIL is not a plain email address (no whitespace, quotes or backslashes)." >&2
  exit 1
fi

content=$(<config/config.yml)
if [[ "${content}" != *"${placeholder}"* ]]; then
  echo "Error: config/config.yml has no ${placeholder} placeholder to replace." >&2
  exit 1
fi

rm -rf config.rendered
cp -R config config.rendered
printf '%s\n' "${content//"${placeholder}"/"${E2E_BILLING_EMAIL}"}" > config.rendered/config.yml
echo "Rendered config.rendered/ from config/ with billing_email taken from E2E_BILLING_EMAIL."
