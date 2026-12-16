## Why

A ruleset can restrict which merge methods a pull request may use on the matching branches, through
`allowed_merge_methods` on the `pull_request` rule (`merge`, `squash`, `rebase`). GitHub has no
per-repository default merge method, so restricting the method per branch is the only way to make the
merge button offer the right one. A repository that promotes `devel` to `pre_release` to `production`
by pull request wants rebase or squash for feature pull requests into `devel`, and a merge commit only
for promotion pull requests, so the branches keep the same commits and never diverge.

The `integrations/github` provider has had the attribute on `github_repository_ruleset` and
`github_organization_ruleset` since 6.10.0, and the module's floor is `>= 6.12.0`. This module drops it
silently: an `allowed_merge_methods` key in YAML is ignored, because the typed repository ruleset
variable has no such attribute and neither ruleset resource maps it (issue #115).

## What Changes

- Accept `allowed_merge_methods` (a non-empty list of `merge`, `squash`, `rebase`) on the `pull_request`
  rule of repository rulesets and organization rulesets, and pass it to the provider.
- When the key is omitted or null, pass null, so the provider leaves the attribute alone. Existing
  rulesets plan with no diff and a new ruleset gets GitHub's default (all three methods). The issue
  proposed defaulting to all three; `design.md` explains why that is not done.
- Validate the value in `scripts/validate-config.py`, for rulesets and for the inline `rules` override
  of a template entry: a list, not empty, only the three known methods, strings, no duplicates.
- Document the key in `config/ruleset/default-rulesets.yml`, `AGENTS.md` and
  `skills/ruleset-authoring/SKILL.md`.

## Impact

- Affected specs: `repository-management`, `org-ruleset-management`
- Affected code: `modules/repository/variables.tf`, `modules/repository/main.tf`, `main.tf`,
  `scripts/validate-config.py`, `tests/`
- Affected docs: `config/ruleset/default-rulesets.yml`, `AGENTS.md`, `skills/ruleset-authoring/SKILL.md`;
  `wiki/Configuration-Reference.md` is in a separate repository and is updated there after release
- No breaking change. The provider floor stays at `>= 6.12.0`. No new input or output.
- Not covered by the e2e fixture: it would restrict merging in the e2e organization; the offline
  `terraform test` covers the mapping instead.
