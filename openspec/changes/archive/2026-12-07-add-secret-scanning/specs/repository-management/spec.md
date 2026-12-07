## MODIFIED Requirements

### Requirement: Supported Organization Settings Keys

The `settings:` block SHALL support the following keys, all optional:

- `default_repository_permission` (string: `none` | `read` | `write` | `admin`)
- `members_can_create_repositories` (bool)
- `members_can_create_public_repositories` (bool)
- `members_can_create_private_repositories` (bool)
- `members_can_create_internal_repositories` (bool, Enterprise only)
- `members_can_fork_private_repositories` (bool)
- `web_commit_signoff_required` (bool)
- `two_factor_requirement` (bool)
- `dependabot_alerts_enabled_for_new_repositories` (bool)
- `dependabot_security_updates_enabled_for_new_repositories` (bool)
- `dependency_graph_enabled_for_new_repositories` (bool)
- `secret_scanning_enabled_for_new_repositories` (bool, any tier)
- `secret_scanning_push_protection_enabled_for_new_repositories` (bool, any tier)
- `advanced_security_enabled_for_new_repositories` (bool, needs a GHAS license)
- `blog` (string)
- `company` (string)
- `description` (string)
- `email` (string)
- `location` (string)

#### Scenario: Member permission configured

- **GIVEN** `settings.default_repository_permission: read`
- **WHEN** Terraform is applied
- **THEN** the `github_organization_settings` resource attribute `default_repository_permission` equals `"read"`

#### Scenario: Profile fields configured

- **GIVEN** `settings.company: "ACME Corp"` and `settings.location: "Berlin"`
- **WHEN** Terraform is applied
- **THEN** the resource attributes `company` and `location` reflect the configured values

### Requirement: Unknown Group and Repository Key Detection

The configuration validator SHALL report keys in group and repository entries that the module does not
consume. Unknown keys SHALL be reported as warnings, not errors, and SHALL NOT cause validation to fail.

The set of valid group keys SHALL be `visibility`, `homepage_url`, `has_wiki`, `has_issues`, `has_projects`,
`has_discussions`, `allow_merge_commit`, `allow_squash_merge`, `allow_rebase_merge`, `allow_auto_merge`,
`allow_update_branch`, `delete_branch_on_merge`, `web_commit_signoff_required`, `vulnerability_alerts`,
`license_template`, `topics`, `teams`, `collaborators`, `rulesets`, `branch_protections`, `webhooks`, `actions`,
`secret_scanning`, and `secret_scanning_push_protection`. The set of valid repository keys SHALL be the valid
group keys plus `description` and `groups`.

#### Scenario: Unknown key in a group

- **WHEN** a group entry contains a key not in the valid group keys
- **THEN** the validator emits a warning naming the group and the unknown key
- **AND** validation still succeeds

#### Scenario: Unknown key in a repository

- **WHEN** a repository entry contains a key not in the valid repository keys
- **THEN** the validator emits a warning naming the repository and the unknown key
- **AND** validation still succeeds

#### Scenario: Dead linear-history key

- **WHEN** a group or repository entry contains `require_linear_history`
- **THEN** the warning states that it is not a repository setting
- **AND** directs the user to a `required_linear_history` rule in a ruleset or branch protection

#### Scenario: All keys valid

- **WHEN** every key in group and repository entries is in the valid key set
- **THEN** the validator emits no unknown-key warnings

## REMOVED Requirements

### Requirement: Enterprise-Only Settings Gating

**Reason**: The rule treated every secret-scanning setting as GHAS and GHAS as Enterprise-only, which dropped
settings that are free on public repositories and licensable outside Enterprise.
**Migration**: Replaced by "Internal Repositories Setting Gating" and "Org Secret Scanning Settings Are Not
Tier-Gated". Consumers need no change; keys that were dropped on `free`, `pro` and `team` are now applied.

## ADDED Requirements

### Requirement: Internal Repositories Setting Gating

`members_can_create_internal_repositories` SHALL be applied only when `subscription` is `enterprise`, because
internal repositories exist only on Enterprise. On other tiers the system SHALL omit it from
`github_organization_settings` and list it in the warnings output.

#### Scenario: Internal repositories setting on non-enterprise tier

- **GIVEN** `subscription: team`
- **AND** `settings.members_can_create_internal_repositories: true`
- **WHEN** Terraform is planned
- **THEN** the `github_organization_settings` resource does NOT include `members_can_create_internal_repositories`
- **AND** the warnings output lists `members_can_create_internal_repositories`

#### Scenario: Internal repositories setting on enterprise tier

- **GIVEN** `subscription: enterprise`
- **AND** `settings.members_can_create_internal_repositories: true`
- **WHEN** Terraform is planned
- **THEN** the `github_organization_settings` resource includes the attribute set to `true`

### Requirement: Org Secret Scanning Settings Are Not Tier-Gated

The system SHALL pass `secret_scanning_enabled_for_new_repositories`,
`secret_scanning_push_protection_enabled_for_new_repositories` and
`advanced_security_enabled_for_new_repositories` to `github_organization_settings` on every `subscription` tier
whenever they are written, so a key the user wrote is never silently dropped.

#### Scenario: Secret scanning setting on non-enterprise tier

- **GIVEN** `subscription: team`
- **AND** `settings.secret_scanning_enabled_for_new_repositories: true`
- **WHEN** Terraform is planned
- **THEN** the `github_organization_settings` resource includes the attribute set to `true`
- **AND** the warnings output does not list it

#### Scenario: Advanced security setting on non-enterprise tier

- **GIVEN** `subscription: team`
- **AND** `settings.advanced_security_enabled_for_new_repositories: true`
- **WHEN** Terraform is planned
- **THEN** the `github_organization_settings` resource includes the attribute set to `true`

### Requirement: Advanced Security License Warning

The validation script SHALL warn when `settings.advanced_security_enabled_for_new_repositories` is `true` and
`subscription` is not `enterprise`, stating that the apply fails without a GHAS license.

#### Scenario: Advanced security on a team organization

- **GIVEN** `subscription: team` and `settings.advanced_security_enabled_for_new_repositories: true`
- **WHEN** the validation script runs
- **THEN** it emits a warning that the apply fails without a GHAS license
- **AND** validation still succeeds

### Requirement: Repository Secret Scanning Settings

Groups and repositories SHALL accept the boolean keys `secret_scanning` and `secret_scanning_push_protection`.
A repository value SHALL take precedence over the merged group value, and a key set in neither SHALL leave the
setting unmanaged rather than defaulting to `false`. The system SHALL set `security_and_analysis` on a
repository only when at least one of the two keys is set, and SHALL NOT expose `advanced_security` or
`code_security`.

#### Scenario: Both keys set on a public repository

- **GIVEN** a public repository with `secret_scanning: true` and `secret_scanning_push_protection: true`
- **WHEN** Terraform is planned
- **THEN** `github_repository` has a `security_and_analysis` block with secret scanning and push protection
  `enabled`
- **AND** the block contains no `advanced_security` setting

#### Scenario: Keys on a private repository

- **GIVEN** a private repository with `secret_scanning: true`
- **WHEN** Terraform is planned
- **THEN** `github_repository` has a `security_and_analysis` block
- **AND** the validation script warns that the apply fails without a GitHub Secret Protection license

#### Scenario: No keys set

- **GIVEN** a repository whose groups and entry set neither key
- **WHEN** Terraform is planned
- **THEN** `github_repository` has no `security_and_analysis` block

#### Scenario: Repository value overrides the group

- **GIVEN** a group with `secret_scanning: true` and a repository in it with `secret_scanning: false`
- **WHEN** the configuration is merged
- **THEN** the repository has `secret_scanning: false`

#### Scenario: Invalid value type

- **GIVEN** a group or repository that sets `secret_scanning` to a string instead of a boolean
- **WHEN** the validation script runs
- **THEN** it reports an error naming the key and the entry

### Requirement: Secret Scanning Pair Resolution

When only one of `secret_scanning` and `secret_scanning_push_protection` is set, the unset one SHALL take the
value of the set one, because the provider writes both settings into state whenever `security_and_analysis` is
present. Setting both decouples them.

#### Scenario: Only one key set

- **GIVEN** a repository with `secret_scanning_push_protection: true` and no `secret_scanning` key
- **WHEN** Terraform is planned
- **THEN** the block enables both settings
