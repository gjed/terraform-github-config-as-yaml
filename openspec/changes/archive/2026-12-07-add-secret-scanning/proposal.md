## Why

Secret scanning and push protection are free on public repositories on every GitHub plan, but the module cannot
turn them on. At the organization level, `yaml-config.tf` treats both `*_for_new_repositories` secret-scanning
keys as GHAS and GHAS as Enterprise-only, so on `free`, `pro` and `team` they are dropped from
`github_organization_settings` and only appear in the warnings output. At the repository level there is no key
at all, so the setting can only be changed in the UI or API and drifts from the YAML.

Tracked in [#106](https://github.com/gjed/terraform-github-config-as-yaml/issues/106) (org level) and
[#107](https://github.com/gjed/terraform-github-config-as-yaml/issues/107) (repository level). Both turn on the
same question, how the module knows an organization has a paid secret-scanning license, so they ship together.

## What Changes

- Org level: pass `secret_scanning_enabled_for_new_repositories` and
  `secret_scanning_push_protection_enabled_for_new_repositories` through on every subscription tier.
- Org level: stop gating `advanced_security_enabled_for_new_repositories` on the tier name. The key's presence
  is the opt-in, so a key the user wrote is never dropped; `scripts/validate-config.py` warns that the apply
  fails without a GHAS license when it is `true` on a tier other than `enterprise`.
- Org level: `members_can_create_internal_repositories` stays Enterprise-only, skipped and listed in the
  warnings output on other tiers.
- Repository level: add `secret_scanning` and `secret_scanning_push_protection` booleans to groups and
  repositories. They merge like the other scalar settings (repository value, else merged group value) but
  default to `null`: an absent key leaves the setting unmanaged.
- Repository level: render a `security_and_analysis` block on `github_repository` only when at least one key is
  set. `advanced_security` and `code_security` are never exposed.
- Warn from `scripts/validate-config.py` when the keys are set on a private or internal repository, where the
  apply fails without a GitHub Secret Protection license.
- Cover both keys on one public repository in the e2e fixture, and assert them in `tests/verify_e2e.py`.

## Capabilities

### New Capabilities

(none)

### Modified Capabilities

- `repository-management`: org settings gating changes, and repositories gain the two secret-scanning keys.
- `e2e-test-fixture`: verification asserts secret scanning and push protection on a public fixture repository.

## Impact

- Affected code: `yaml-config.tf`, `main.tf`, `modules/repository/{main,variables}.tf`,
  `scripts/validate-config.py`, `tests/`.
- Affected docs: `docs/CONFIGURATION.md`, `config/group/default-groups.yml`, `config/config.yml`, `README.md`,
  `AGENTS.md`, `tests/e2e/README.md`.
- No breaking change. Org keys that were silently dropped on `free`, `pro` and `team` are now applied; a
  consumer that wrote them on those tiers gets the setting it asked for. New repository keys are optional.
- The `*_for_new_repositories` parameters of `PATCH /orgs/{org}` are being closed down upstream in favour of
  code security configurations. The change follows the documented parameters; it was not exercised on a Team
  organization.
