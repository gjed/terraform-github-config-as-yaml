## Why

Every plan with `integrations/github` v6.13.0 warns about deprecated arguments
([#109](https://github.com/gjed/terraform-github-config-as-yaml/issues/109)). The warnings reach
every consumer, and the provider will remove the arguments in a future major release.

- `github_team_settings` sets `notify` inside `review_request_delegation`. The provider says to use
  the top-level `notify` attribute, which exists since v6.12.0, the lowest version the module allows.
- `github_actions_organization_secret` and `github_dependabot_organization_secret` set
  `selected_repository_ids`. The provider says to manage repository access with
  `github_actions_organization_secret_repositories` and
  `github_dependabot_organization_secret_repositories`.

[PR #92](https://github.com/gjed/terraform-github-config-as-yaml/pull/92) kept
`selected_repository_ids` on the org secret resources and deferred the migration.
`selected_repository_ids` on `github_actions_organization_variable` is not deprecated and stays.

## What Changes

- Set the top-level `notify` on `github_team_settings`. The module input and its default (`true`)
  do not change.
- Stop setting `selected_repository_ids` on the two org secret resources. For secrets with
  `visibility: selected`, create one `_repositories` resource per secret with the same repository
  ID resolution and the existing preconditions.
- Add `lifecycle { ignore_changes = [selected_repository_ids] }` to the two org secret resources.
  The attribute is Optional and not Computed, so removing it from the configuration would plan an
  update that sends an empty repository list before the new resource sets the repositories. Ignoring
  it keeps the first plan after an upgrade from touching the secret. Naming a deprecated attribute
  there leaves two "Deprecated attribute" warnings (not "Argument is deprecated") until the provider
  drops the argument.
- Cover `selected`, `all` and `private` visibility for both secret types in the offline plan tests.

## Impact

- Affected specs: `org-secrets-and-variables`
- Affected code: `modules/team/main.tf`, `org-secrets.tf`
- Affected tests: `tests/secrets.tftest.hcl` and its fixtures
- Affected docs: the secrets section of `docs/CONFIGURATION.md` and `AGENTS.md`
- Existing resource addresses do not change, so no secret is destroyed or recreated. A consumer's
  first plan after upgrading creates one `_repositories` resource per selected secret and, for each
  team with `notify` set, updates `github_team_settings` in place.
- No provider version constraint changes.
