# Design

## Context

The module reads `<config_path>/config.yml` with `file()` and `yamldecode()`, so there is no input for a single
setting and the YAML itself must carry `billing_email`. `tests/e2e/main.tf` hard-codes `${path.module}/config`. The
repository is public and Actions logs are public, so the address must not be committed and must not appear in logs.
The `e2e` environment only accepts runs from `main`.

## Goals / Non-Goals

**Goals:**

- No real address in the repository; the value comes from `E2E_BILLING_EMAIL`.
- A missing value fails fast with a clear message; the value is never printed.
- A local run leaves no modified tracked file behind.
- Destroy never runs the provider's settings delete.

**Non-Goals:**

- Module resource changes, upstream provider changes, the 500s on custom property schema deletes, and the
  deprecation warnings.

## Decisions

- **Render a copy of the config tree.** `tests/e2e/render-config.sh` copies `config/` to the gitignored
  `config.rendered/` and replaces the `__E2E_BILLING_EMAIL__` placeholder. `tests/e2e/main.tf` reads the new
  `config_path` variable and falls back to `config/`, so `terraform validate` still works without credentials.
  Alternatives: replacing the placeholder in place (modifies a tracked file on every local run), or a generated
  `config.yml` only (the module reads the whole tree from one path, so a partial copy would not work).
- **Secret, not variable.** `terraform plan` prints `billing_email`, and Actions masks secrets but not variables.
- **Placeholder stays a valid string.** `scripts/validate-config.py` only requires a non-empty string, so the committed
  fixture still validates.
- **Value check without echo.** The script rejects values that are not a plain `local@domain` token (no whitespace,
  quote or backslash) so the substitution cannot break the YAML, and its messages never include the value.
- **State removal in a helper script.** `tests/e2e/forget-org-settings.sh` runs `terraform state rm` for
  `module.github_org.github_organization_settings.this[0]` only when `terraform state list` shows it, so a destroy after
  a failed apply still works. The workflow and the Makefile share it. The comment links the provider line that resets
  the address. The organization keeps the applied settings; it is a throwaway test organization.

## Risks / Trade-offs

- A new module resource inside `github_organization_settings` would not be destroyed with the rest. Accepted: the
  settings are org-wide and cannot be deleted meaningfully.
- The `e2e` environment needs the secret and a verified primary billing contact before the first run; the PR lists
  the manual steps.
