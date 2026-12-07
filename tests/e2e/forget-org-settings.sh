#!/usr/bin/env bash
# Removes github_organization_settings from state so `terraform destroy` skips it.
#
# The provider's delete resets billing_email to the literal email@example.com:
# https://github.com/integrations/terraform-provider-github/blob/v6.13.0/github/resource_github_organization_settings.go#L540
# Since GitHub verifies billing contacts, PATCH /orgs/{org} rejects that address
# with 422 and the destroy fails. The organization keeps the settings the run
# applied, which is fine for a throwaway test organization.
#
# Does nothing when the resource is not in state (for example after a failed apply).
# Run it from tests/e2e after `terraform init`.
set -euo pipefail

address='module.github_org.github_organization_settings.this[0]'

state=$(terraform state list || true)
if grep -qxF "${address}" <<< "${state}"; then
  terraform state rm "${address}"
else
  echo "${address} is not in state, nothing to remove."
fi
