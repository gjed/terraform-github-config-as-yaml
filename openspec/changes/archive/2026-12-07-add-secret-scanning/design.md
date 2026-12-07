## Context

`yaml-config.tf` gates four org settings on `subscription == "enterprise"` (`ghas_settings_enabled`,
`enterprise_only_keys`). Two of them, the secret-scanning pair, are free on public repositories on every plan, and
the paid license for private and internal repositories (GitHub Secret Protection, formerly part of GHAS) can be
bought on Team. The module has no way to read which license an organization holds, so the tier name is the only
signal it has, and it is the wrong one. See proposal.md for the motivation.

At the repository level, `github_repository.security_and_analysis` in provider v6.13.0 is
`Optional + Computed`, and every nested block is optional, but `flattenSecurityAndAnalysis` always writes
`secret_scanning` and `secret_scanning_push_protection` back into state. Provider issue
[#3177](https://github.com/integrations/terraform-provider-github/issues/3177) is the consequence: a config that
sets one of the two blocks plans a removal of the other, forever. `calculateSecurityAndAnalysis` only sends the
blocks present in config, and the provider skips the field entirely when `security_and_analysis` has no change.

## Goals / Non-Goals

**Goals:**

- Never drop an org key the user wrote because of the tier name.
- Manage the two repository settings without a perpetual diff and without exposing provider bugs.

**Non-Goals:**

- Detecting the license, code security configurations, `advanced_security` or `code_security` on repositories,
  AI detection and non-provider patterns.

## Decisions

- **`advanced_security_enabled_for_new_repositories` is gated by presence, not by a new key.** The key being
  written is the opt-in: it is passed through on every tier and the validation script warns when it is `true` on
  a tier other than `enterprise`. An explicit `ghas: true` toggle would duplicate the key it enables and still
  could not prove the license. Rejected: inferring from `subscription`, which is what dropped keys in #106.
- **`members_can_create_internal_repositories` keeps its tier gate**, because internal repositories only exist on
  Enterprise. `enterprise_only_keys` shrinks to that one key and `ghas_settings_enabled` goes away, so
  `org_settings_warnings` lists only what is still skipped.
- **Org secret-scanning keys get no warning.** They apply to new public repositories on every plan; whether they
  also apply to new private repositories depends on a license the module cannot see.
- **Repository keys default to `null`, not `false`.** An absent key must not turn a feature off that was enabled
  in the UI. This mirrors the org settings, which already treat absent keys as unmanaged.
- **The unset key of the pair follows the set key.** Rendering only one nested block plans a removal of the
  other (#3177), and rendering `disabled` for it would force a state the user never asked for. The block is
  rendered with both statuses, taking `secret_scanning_push_protection` from `secret_scanning` when it is unset
  and the reverse. This also holds GitHub's own coupling: push protection needs secret scanning. Setting both
  keys decouples them. Rejected: requiring both keys together, which makes the common case harder to write.
- **`advanced_security` and `code_security` are not rendered.** GitHub rejects `advanced_security` on public
  repositories and on organizations with split licensing, and `code_security` is a permanent diff
  ([#3501](https://github.com/integrations/terraform-provider-github/issues/3501)).
- **Private and internal repositories may set the keys.** The validation script warns that the apply fails
  without a Secret Protection license instead of the module refusing the configuration.

## Risks / Trade-offs

- The `*_for_new_repositories` parameters are being closed down upstream in favour of code security
  configurations, and this was not exercised on a Team organization. → Based on the `PATCH /orgs/{org}` docs;
  the nightly e2e run covers the repository keys on the free plan, and a failure on the org keys surfaces on the
  first apply of an affected consumer.
- If the API reports `advanced_security` for a repository, the provider would plan its removal because the
  module never renders it. → Not observed for public repositories in the provider's own example, which sets
  only the two secret-scanning blocks; the nightly e2e run is the check. A private repository in an
  organization with the full GHAS license may report it; the module does not manage that setting, and
  exposing it later is a separate change.
- A user who sets only `secret_scanning_push_protection: false` also turns secret scanning off. → Documented;
  setting both keys avoids it.
