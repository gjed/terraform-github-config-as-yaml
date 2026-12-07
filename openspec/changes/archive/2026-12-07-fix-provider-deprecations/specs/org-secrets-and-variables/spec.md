## MODIFIED Requirements

### Requirement: Organization-level Actions secrets

The module SHALL support defining GitHub Actions organization secrets via YAML files in
`config/secret/`. Each secret is defined under the `actions_secrets` key with a name, a
`value` using the `env:VAR_NAME` pattern, and a `visibility` setting (`all`, `private`,
or `selected`). When `visibility` is `selected`, a `selected_repositories` list of
repository names MUST be provided. The secret value SHALL be resolved from the
`secret_values` Terraform input variable at plan time. The module SHALL create a
`github_actions_organization_secret` resource for each defined secret. The module SHALL NOT set
the deprecated `selected_repository_ids` argument on that resource. Repository access for a
secret with `visibility: selected` SHALL be managed by a
`github_actions_organization_secret_repositories` resource, which SHALL exist only for secrets
with `visibility: selected`.

#### Scenario: Create an org-level Actions secret with visibility "all"

- **WHEN** a YAML file in `config/secret/` contains an `actions_secrets` entry with
  `visibility: all` and `value: "env:MY_TOKEN"`
- **THEN** the module creates a `github_actions_organization_secret` with the secret name,
  the resolved value from `secret_values["MY_TOKEN"]`, and `visibility = "all"`
- **AND** no `github_actions_organization_secret_repositories` resource is created for it

#### Scenario: Create an org-level Actions secret with visibility "private"

- **WHEN** a YAML file in `config/secret/` contains an `actions_secrets` entry with
  `visibility: private`
- **THEN** the module creates a `github_actions_organization_secret` with `visibility = "private"`
- **AND** no `github_actions_organization_secret_repositories` resource is created for it

#### Scenario: Create an org-level Actions secret with visibility "selected"

- **WHEN** a YAML file in `config/secret/` contains an `actions_secrets` entry with
  `visibility: selected` and `selected_repositories: [repo-a, repo-b]`
- **THEN** the module creates a `github_actions_organization_secret` with
  `visibility = "selected"` and without `selected_repository_ids`
- **AND** the module creates a `github_actions_organization_secret_repositories` resource for the
  secret whose `selected_repository_ids` are the IDs of `repo-a` and `repo-b` from the managed
  repository set

#### Scenario: Missing env reference in secret_values

- **WHEN** a secret references `env:UNDEFINED_VAR` and `secret_values` does not contain
  the key `UNDEFINED_VAR`
- **THEN** the module SHALL surface a validation error at plan time

#### Scenario: Org secrets on personal account

- **WHEN** `is_organization` is `false` in `config/config.yml`
- **THEN** all organization-level secret/variable resources SHALL be skipped (no error)

#### Scenario: Upgrade keeps Actions secret repository access

- **GIVEN** state from a version that set `selected_repository_ids` on a selected secret
- **WHEN** the first plan after the upgrade runs
- **THEN** the secret resource shows no change
- **AND** the plan creates one `_repositories` resource per selected secret
- **AND** no secret is destroyed or recreated

### Requirement: Organization-level Dependabot secrets

The module SHALL support defining Dependabot organization secrets via YAML files in
`config/secret/`. Each secret is defined under the `dependabot_secrets` key with a name,
a `value` using the `env:VAR_NAME` pattern, and a `visibility` setting. The module SHALL
create a `github_dependabot_organization_secret` resource for each defined secret. The module
SHALL NOT set the deprecated `selected_repository_ids` argument on that resource. Repository access
for a secret with `visibility: selected` SHALL be managed by a
`github_dependabot_organization_secret_repositories` resource, which SHALL exist only for secrets
with `visibility: selected`.

#### Scenario: Create an org-level Dependabot secret

- **WHEN** a YAML file in `config/secret/` contains a `dependabot_secrets` entry with
  `value: "env:REGISTRY_PASSWORD"` and `visibility: private`
- **THEN** the module creates a `github_dependabot_organization_secret` with the resolved
  value and `visibility = "private"`
- **AND** no `github_dependabot_organization_secret_repositories` resource is created for it

#### Scenario: Dependabot secret with visibility "all"

- **WHEN** a `dependabot_secrets` entry has `visibility: all`
- **THEN** the module creates the secret with `visibility = "all"`
- **AND** no `github_dependabot_organization_secret_repositories` resource is created for it

#### Scenario: Dependabot secret with selected repositories

- **WHEN** a `dependabot_secrets` entry has `visibility: selected` and
  `selected_repositories: [my-api]`
- **THEN** the module creates the secret with `visibility = "selected"` and without
  `selected_repository_ids`
- **AND** the module creates a `github_dependabot_organization_secret_repositories` resource for the
  secret whose `selected_repository_ids` are the ID of `my-api` from the managed repository set

#### Scenario: Upgrade keeps Dependabot secret repository access

- **GIVEN** state from a version that set `selected_repository_ids` on a selected secret
- **WHEN** the first plan after the upgrade runs
- **THEN** the secret resource shows no change
- **AND** the plan creates one `_repositories` resource per selected secret
- **AND** no secret is destroyed or recreated
