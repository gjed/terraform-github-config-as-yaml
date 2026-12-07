## Why

Since 2026-12-04 GitHub rejects `PATCH /orgs/{org}` with
`422 Verify an email and set it as primary from the contacts list.` when `billing_email` is not a verified billing
contact. The e2e fixture sets `billing@example.com`, which can never be verified, so the nightly E2E run has failed
since 2026-12-05. The provider's delete also resets `billing_email` to the literal `email@example.com`, so the e2e
destroy fails the same way as soon as apply passes again. Consumers of the module hit both failures too, and nothing
documents them.

## What Changes

- The e2e fixture no longer commits a billing address. `tests/e2e/config/config.yml` holds a placeholder, and the run
  renders a copy of the config tree with the value of `E2E_BILLING_EMAIL` (the `e2e` environment secret in CI, an
  environment variable locally). The run fails fast with a clear message when it is missing and never prints it.
- The e2e destroy (workflow and `tests/e2e/Makefile`) removes `github_organization_settings` from state before
  `terraform destroy`, when it is in state, so the provider's reset to `email@example.com` never runs.
- `docs/CONFIGURATION.md`, the `settings:` comments in `config/config.yml` and `tests/e2e/README.md` document that
  `billing_email` must be a verified billing contact, how to get one verified, and that dropping `settings:` or
  destroying needs `terraform state rm` of `github_organization_settings` first.
- No module resource changes: `github_organization_settings` and the `billing_email` requirement stay as they are.

## Capabilities

### New Capabilities

(none)

### Modified Capabilities

- `e2e-test-fixture`: the fixture takes `billing_email` from the environment, fails fast without it, never commits or
  prints it, and removes org settings from state before destroy; the setup documentation covers the billing contact.

## Impact

- `.github/workflows/e2e.yml`: new secret in the job environment, a fail-fast check, a render step, and the state
  removal in the destroy step.
- `tests/e2e/`: `config/config.yml`, `main.tf`, `variables.tf`, `Makefile`, `.gitignore`, `README.md`, and two small
  helper scripts.
- `docs/CONFIGURATION.md`, `config/config.yml` (comments only).
- One-time setup in the test organization: a verified primary billing contact and the `E2E_BILLING_EMAIL` secret.
