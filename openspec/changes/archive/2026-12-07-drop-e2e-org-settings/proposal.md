## Why

The e2e fixture applies a `settings:` block, so every run updates `github_organization_settings`. The provider sends
`billing_email` on each update, and since 2026-12-04 GitHub rejects one that is not a verified billing contact. The
`fix-e2e-billing-email` change kept the coverage by taking a verified address from the `E2E_BILLING_EMAIL` secret, but
that needs manual setup on the test organization that was never done, so the E2E run still fails. Nothing in
`tests/verify_e2e.py` asserts an org setting, so the coverage only proved that the update call succeeds.

## What Changes

- Remove the `settings:` block from `tests/e2e/config/config.yml`, with a comment stating why.
- Revert the `fix-e2e-billing-email` machinery: `render-config.sh`, `forget-org-settings.sh`, the `config_path`
  variable, the `E2E_BILLING_EMAIL` secret and fail-fast check in `.github/workflows/e2e.yml`, and the related
  `Makefile`, `.gitignore` and README content.
- `tests/e2e/README.md` documents that organization settings are not covered and why, and links to
  "Billing email" in `docs/CONFIGURATION.md`, which already documents the issue for consumers.
- No module change.

## Capabilities

### New Capabilities

(none)

### Modified Capabilities

- `e2e-test-fixture`: org settings leave the required feature coverage, the billing email and state removal
  requirements are removed, and the README documents the gap.

## Impact

- `.github/workflows/e2e.yml`, `tests/e2e/` (`config/config.yml`, `main.tf`, `variables.tf`, `Makefile`,
  `.gitignore`, `README.md`, two scripts deleted).
- The `e2e` environment needs only `E2E_GITHUB_TOKEN` and `E2E_GITHUB_ORG` again.
- `github_organization_settings` is no longer exercised against the live API.
