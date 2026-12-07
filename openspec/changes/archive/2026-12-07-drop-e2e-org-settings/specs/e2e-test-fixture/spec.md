# Spec Delta

## MODIFIED Requirements

### Requirement: E2E fixture covers every module feature

The YAML config tree at `tests/e2e/config/` SHALL contain at least one example of every
feature supported by the module, as enumerated below. Each feature SHALL be exercised by
a named resource prefixed with `e2e-`.

Features that MUST be covered:

**Repositories:** public visibility, private visibility, `homepage_url`, all merge
strategies (`allow_merge_commit`, `allow_squash_merge`, `allow_rebase_merge`),
`allow_auto_merge`, `allow_update_branch`, `delete_branch_on_merge`,
`web_commit_signoff_required`, `vulnerability_alerts`, `license_template`, `topics`.

**Groups:** single-group inheritance, multi-group inheritance with scalar override by later
group, topics merge across groups, rulesets list from group, webhooks from group (string
reference), `branch_protections` from group, `actions` config in group.

**Rulesets (repository-scoped):** every rule type — `deletion`, `non_fast_forward`,
`required_linear_history`, `required_signatures`, `pull_request` (with all parameters),
`required_status_checks`, `commit_message_pattern`, `branch_name_pattern`; `bypass_actors`;
`target: tag`; `enforcement: evaluate`; template reference (`template:` key); inline
template override.

**Rulesets (org-scoped):** at least one ruleset with `scope: organization` and
`repository_name` conditions.

**Branch protections:** `pattern`, `enforce_admins`, `required_pull_request_reviews` (all
sub-fields), `required_status_checks`, `allows_deletions`, `allows_force_pushes`.

**Teams:** root team (tier 0), tier-1 child team, tier-2 grandchild team; `privacy: closed`,
`privacy: secret`; `review_request_delegation`.

**Webhooks:** repo-level string reference, repo-level inline definition, `content_type`,
`events`, `active`, `insecure_ssl`, `env:VAR_NAME` secret pattern; org-level webhook via
`org_webhooks` in `config.yml`.

**Actions (repo):** `allowed_actions: selected`, `github_owned_allowed`,
`verified_allowed`, `patterns_allowed` merged from multiple groups + repo.

**Actions (org):** `enabled_repositories`, `allowed_actions`, `allowed_actions_config`,
`default_workflow_permissions`, `can_approve_pull_request_reviews`.

**Subdirectory loading:** a repository defined in a subdirectory of `config/repository/`
(e.g. `config/repository/partitioned/`) alongside top-level `*.yml` files, loaded without
any selection variable.

Organization settings (`settings:`) SHALL NOT be covered. The provider sends `billing_email` on every update of
`github_organization_settings`, and GitHub rejects an address that is not a verified billing contact of the
organization, so covering them would need manual setup of a real address on the test organization.

#### Scenario: All declared repositories appear in Terraform outputs

- **WHEN** `terraform apply` completes successfully
- **THEN** `terraform output -json | jq '.repositories.value | keys'` lists every
  repository declared in `tests/e2e/config/repository/`

#### Scenario: Partition-loaded repo appears in outputs

- **WHEN** `terraform apply` completes
- **THEN** `e2e-partitioned-repo` (defined in `config/repository/partitioned/`) appears in the
  `repositories` output

#### Scenario: Organization settings are not applied

- **WHEN** the e2e run applies the fixture
- **THEN** `github_organization_settings` is not in the plan and no billing email is needed

### Requirement: Fixture is isolated and destroyable

All resources created by the fixture SHALL use the `e2e-` prefix. The fixture SHALL set
`archive_on_destroy = false` so that `terraform destroy` in `tests/e2e/` hard-deletes all
provisioned resources and leaves no orphan resources in the test org (the module default of
`archive_on_destroy = true` would otherwise archive repositories, leaving their names taken).

#### Scenario: Destroy removes all e2e resources

- **GIVEN** the fixture sets `archive_on_destroy = false`
- **WHEN** `terraform destroy` is run after a successful apply
- **THEN** all `e2e-*` repositories, teams, rulesets, webhooks, and branch protections
  are permanently deleted from the test org

### Requirement: Setup is documented

A `README.md` at `tests/e2e/` SHALL document: prerequisites (test org, GitHub token,
webhook.site URLs), step-by-step run instructions, a feature coverage table, how to
enable team-tier testing (change `subscription` + upgrade org), and how to test membership
management.

The token section SHALL specify a **fine-grained** personal access token scoped to the test
organization, and SHALL enumerate the exact organization and repository permissions required. A
classic token SHALL NOT be presented as the recommended option, because it grants access to
every organization the holder belongs to and this token can delete repositories.

The prerequisites SHALL state which features are skipped on a free-tier organization —
organization rulesets, and branch protections on private repositories — and that verification
asserts those skips, so a free-tier organization is a valid configuration rather than a
degraded one.

The README SHALL state that organization settings are not covered, explain the verified billing contact
requirement behind it, and link to the billing email section of `docs/CONFIGURATION.md`.

#### Scenario: New contributor can follow README without prior knowledge

- **WHEN** a developer reads `tests/e2e/README.md`
- **THEN** they can set up and run the full E2E test without consulting any other document

#### Scenario: Token permissions are copyable

- **WHEN** a developer creates the token described in the README
- **THEN** the listed permissions are sufficient for apply, verify, and destroy
- **AND** no permission beyond the test organization is requested

#### Scenario: Coverage gap is explained

- **WHEN** a developer looks for organization settings in the README feature coverage
- **THEN** the README states they are not covered and why

## REMOVED Requirements

### Requirement: E2E billing email comes from the environment

**Reason**: The fixture no longer applies organization settings, so it needs no billing email.

**Migration**: None. The `E2E_BILLING_EMAIL` secret of the `e2e` environment is no longer read and can be deleted.

### Requirement: E2E destroy never runs the organization settings delete

**Reason**: `github_organization_settings` is never in the fixture state, so there is nothing to remove before
destroy.

**Migration**: None.

### Requirement: Billing contact setup is documented

**Reason**: No billing contact is needed. The README documents why organization settings are not covered instead.

**Migration**: None.
