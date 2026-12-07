# e2e-test-fixture Specification

## Purpose

Define the end-to-end test fixture that provisions a complete GitHub organization using every
feature of this module, then verifies the result against the live GitHub API. This spec covers
the fixture's Terraform root module, its feature coverage, the post-apply verification script,
the Makefile entry points, isolation and teardown, and the setup documentation.

## Requirements

### Requirement: E2E fixture Terraform root module exists

A self-contained Terraform root module SHALL exist at `tests/e2e/` that references the
module root via `source = "../../"` and exposes `var.github_org`, `var.test_user`,
`var.webhook_secret`, and `var.membership_management_enabled`.

#### Scenario: Module can be initialised without credentials

- **WHEN** a developer runs `terraform init` in `tests/e2e/`
- **THEN** provider plugins download successfully and no errors are produced

#### Scenario: Module validates without a real org

- **WHEN** a developer runs `TF_VAR_github_org=placeholder terraform validate` in `tests/e2e/`
- **THEN** `terraform validate` exits 0 with "Success! The configuration is valid."

---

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

**Org settings:** `billing_email`, `company`, `blog`, `default_repository_permission`,
`members_can_create_repositories`, `dependabot_alerts_enabled_for_new_repositories`,
`dependency_graph_enabled_for_new_repositories`.

**Subdirectory loading:** a repository defined in a subdirectory of `config/repository/`
(e.g. `config/repository/partitioned/`) alongside top-level `*.yml` files, loaded without
any selection variable.

#### Scenario: All declared repositories appear in Terraform outputs

- **WHEN** `terraform apply` completes successfully
- **THEN** `terraform output -json | jq '.repositories.value | keys'` lists every
  repository declared in `tests/e2e/config/repository/`

#### Scenario: Partition-loaded repo appears in outputs

- **WHEN** `terraform apply` completes
- **THEN** `e2e-partitioned-repo` (defined in `config/repository/partitioned/`) appears in the
  `repositories` output

### Requirement: Subscription-gating outputs are exercised

The fixture, running with `subscription: free`, SHALL produce non-null
`subscription_warnings` and non-null `skipped_org_rulesets` outputs, demonstrating that
the subscription-tier gating logic fires correctly.

#### Scenario: subscription_warnings fires for private repo with ruleset on free tier

- **WHEN** `subscription: free` is set in `config/config.yml`
- **AND** a private repository references a ruleset
- **THEN** `terraform output subscription_warnings` is non-null and lists that repository

#### Scenario: skipped_org_rulesets fires for org-scoped ruleset on free tier

- **WHEN** `subscription: free` is set in `config/config.yml`
- **AND** at least one ruleset with `scope: organization` is defined
- **THEN** `terraform output skipped_org_rulesets` is non-null and lists that ruleset

---

### Requirement: Post-apply verification script asserts provisioned state

A Python script at `tests/verify_e2e.py` SHALL read `terraform output -json` from a file
argument, connect to the GitHub API using `GITHUB_TOKEN`, and assert that:

- Every repository in the `repositories` output exists on GitHub with the correct
  `visibility` value
- Every team in the `managed_teams` output exists on GitHub (by slug)
- `subscription_warnings` is non-null (on free tier with private rulesets)
- `skipped_org_rulesets` is non-null (on free tier with org ruleset)
- `org_webhooks` output contains `e2e-org-webhook`
- `duplicate_key_warnings` output is null
- `e2e-partitioned-repo` is present in the `repositories` output

The script SHALL exit 0 when all assertions pass and exit non-zero when any assertion fails,
printing a summary of passed and failed checks.

#### Scenario: All checks pass on a clean apply

- **WHEN** `terraform apply` completed without errors
- **AND** `GITHUB_TOKEN` is set with read access to the test org
- **WHEN** `python3 tests/verify_e2e.py /tmp/e2e_outputs.json` is run
- **THEN** the script exits 0 and prints "N passed, 0 failed"

#### Scenario: Script exits non-zero on missing repository

- **WHEN** a repository was not provisioned (e.g., apply skipped or destroyed)
- **THEN** the script exits non-zero and prints a failure line for that repository

---

### Requirement: E2E workflow is runnable via Makefile

A `Makefile` at `tests/e2e/` SHALL provide targets: `init`, `validate`, `plan`, `apply`,
`verify`, `destroy`, `clean`. The root `Makefile` SHALL delegate via `e2e-init`,
`e2e-plan`, `e2e-apply`, `e2e-verify`, `e2e-destroy` targets.

#### Scenario: Root Makefile delegates to tests/e2e/Makefile

- **WHEN** `make e2e-plan` is run from the repo root
- **THEN** `terraform plan` is executed inside `tests/e2e/`

---

### Requirement: Fixture is isolated and destroyable

All resources created by the fixture SHALL use the `e2e-` prefix. The fixture SHALL set
`archive_on_destroy = false` so that `terraform destroy` in `tests/e2e/` hard-deletes all
provisioned resources and leaves no orphan resources in the test org (the module default of
`archive_on_destroy = true` would otherwise archive repositories, leaving their names taken).
The one exception is the organization settings, which are removed from state before destroy and
keep the values the run applied.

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

#### Scenario: New contributor can follow README without prior knowledge

- **WHEN** a developer reads `tests/e2e/README.md`
- **THEN** they can set up and run the full E2E test without consulting any other document

#### Scenario: Token permissions are copyable

- **WHEN** a developer creates the token described in the README
- **THEN** the listed permissions are sufficient for apply, verify, and destroy
- **AND** no permission beyond the test organization is requested

### Requirement: E2E fixture runs in CI on a schedule

A workflow at `.github/workflows/e2e.yml` SHALL run the e2e fixture end to end: `init`,
`validate`, `plan`, `apply`, verify, then `destroy`.

The workflow SHALL be triggered by `workflow_dispatch` and by a nightly `schedule`. It SHALL
NOT be triggered by `pull_request`. Fork pull requests cannot read repository secrets, so a
pull-request trigger would silently skip the run, and exposing a token that can delete
repositories to arbitrary workflow edits on a public repository is not acceptable.

The credentials SHALL be held in a GitHub Environment named `e2e`, so they are not readable by
every workflow in the repository and can carry environment protection rules. The workflow SHALL
read the token from `secrets.E2E_GITHUB_TOKEN` and the target organization from
`vars.E2E_GITHUB_ORG`.

The workflow SHALL declare a `concurrency` group that queues rather than cancels, because two
concurrent runs would contend for the same repositories in the test organization and a
cancelled run would strand resources.

#### Scenario: Nightly run provisions, verifies, and destroys

- **WHEN** the scheduled trigger fires
- **THEN** the fixture is applied against the configured organization
- **AND** `tests/verify_e2e.py` runs against the live GitHub API
- **AND** all provisioned resources are destroyed before the job finishes

#### Scenario: Destroy runs even when apply or verify fails

- **GIVEN** `terraform apply` or the verification step exits non-zero
- **WHEN** the job reaches the destroy step
- **THEN** `terraform destroy` still runs, because the step is conditioned on `always()`
- **AND** no `e2e-*` resources are left behind in the organization

#### Scenario: Debug run may retain resources

- **GIVEN** the workflow is dispatched manually with `skip_destroy` set to true
- **WHEN** the run completes
- **THEN** the destroy step is skipped
- **AND** a warning annotation reports that resources remain and must be removed manually

#### Scenario: Missing configuration fails fast

- **GIVEN** `secrets.E2E_GITHUB_TOKEN` or `vars.E2E_GITHUB_ORG` is not set
- **WHEN** the workflow runs
- **THEN** it fails at the first step with an error naming the missing value
- **AND** no Terraform command is executed

#### Scenario: Pull requests do not trigger the fixture

- **WHEN** a pull request is opened or updated
- **THEN** the e2e workflow does not run

### Requirement: Fixture targets a dedicated organization by default

The committed fixture configuration SHALL name the organization used by this repository's CI in
both places the value is required: `github_org` in `tests/e2e/terraform.tfvars.example` and
`organization` in `tests/e2e/config/config.yml`.

The README SHALL state that forks must change both values to their own throwaway organization
before running the fixture.

#### Scenario: Fixture is runnable without editing placeholders

- **WHEN** a maintainer copies `terraform.tfvars.example` to `terraform.tfvars`
- **THEN** no placeholder substitution is required to run against this repository's test org

#### Scenario: Fork is told which values to change

- **WHEN** a contributor working on a fork reads `tests/e2e/README.md`
- **THEN** the README names both files that must be updated to point at their own organization

### Requirement: Verification asserts branch protection tier gating

`tests/verify_e2e.py` SHALL assert that the `skipped_branch_protections` output matches the
subscription tier.

On `free`, the output SHALL be non-null and SHALL list every private repository that has branch
protections, and SHALL NOT list public repositories. On a paid tier, the output SHALL be null.

The script SHALL additionally confirm the decision against the GitHub API rather than relying
only on Terraform's own output: a public repository with branch protections SHALL report its
default branch as protected, and a repository reported as skipped SHALL report its default
branch as unprotected.

A repository with no default branch yet SHALL NOT be treated as a failure, since there is no
branch to protect.

#### Scenario: Free tier skips private repositories

- **GIVEN** the fixture runs with `subscription: free`
- **WHEN** verification runs
- **THEN** `skipped_branch_protections` lists `e2e-internal-private` and `e2e-multi-group`
- **AND** it does not list the public `e2e-full-featured`

#### Scenario: Live state matches the gating decision

- **GIVEN** `skipped_branch_protections` lists a repository
- **WHEN** the GitHub API is queried for that repository's default branch
- **THEN** the branch reports `protected: false`
- **AND** the public repository's default branch reports `protected: true`

#### Scenario: Empty repository is not a failure

- **GIVEN** a repository has been created but has no commits, so no default branch exists
- **WHEN** verification queries its branch protection state
- **THEN** the check passes without asserting protection state

### Requirement: Verification asserts vulnerability alerts

`tests/verify_e2e.py` SHALL assert that Dependabot vulnerability alerts are enabled on every
repository in the `repositories` output, since every fixture repository inherits
`vulnerability_alerts: true` from its group.

This covers `github_repository_vulnerability_alerts`, which replaced the deprecated inline
repository argument and was otherwise unverified.

#### Scenario: Alerts enabled on every fixture repository

- **WHEN** verification runs after a successful apply
- **THEN** each repository reports vulnerability alerts as enabled via the GitHub API

### Requirement: Verification dependencies are declared

A `requirements.txt` at `tests/e2e/` SHALL declare the Python dependencies needed by
`tests/verify_e2e.py`. It SHALL be kept separate from the repository root `requirements.txt`,
because those dependencies are only needed for a live fixture run and not for pre-commit or the
unit test suite.

#### Scenario: Dependencies install from a declared file

- **WHEN** `pip install -r tests/e2e/requirements.txt` is run
- **THEN** PyGithub is installed and `tests/verify_e2e.py` can be executed

### Requirement: E2E billing email comes from the environment

The fixture SHALL NOT commit a billing address. The run SHALL take `settings.billing_email` from the
`E2E_BILLING_EMAIL` environment variable (the `E2E_BILLING_EMAIL` secret of the `e2e` environment in CI), SHALL fail
before any Terraform command with a clear message when it is missing, and SHALL NOT print the value.

#### Scenario: Missing billing email fails fast

- **WHEN** the e2e run starts and `E2E_BILLING_EMAIL` is unset or empty
- **THEN** the run exits non-zero before `terraform init` and names `E2E_BILLING_EMAIL` in the error, without a value

#### Scenario: Billing email is injected without touching tracked files

- **WHEN** the e2e run renders its configuration with `E2E_BILLING_EMAIL` set
- **THEN** Terraform reads a generated copy of `tests/e2e/config/` whose `settings.billing_email` is that value
- **AND** no tracked file is modified and the value is not printed

### Requirement: E2E destroy never runs the organization settings delete

The e2e destroy, in the workflow and in `tests/e2e/Makefile`, SHALL remove `github_organization_settings` from state
before `terraform destroy`, only when it is in state, because the provider's delete resets `billing_email` to a
literal address that GitHub rejects with `422`.

#### Scenario: Destroy after a successful apply

- **WHEN** the destroy step runs and `github_organization_settings` is in state
- **THEN** it is removed from state before `terraform destroy`, which then deletes the other resources

#### Scenario: Destroy after a failed apply

- **WHEN** the destroy step runs and `github_organization_settings` is not in state
- **THEN** the state removal is skipped without an error and `terraform destroy` runs

### Requirement: Billing contact setup is documented

`tests/e2e/README.md` SHALL document that `billing_email` must be a verified billing contact of the test
organization (an address matching a verified email of an organization owner verifies immediately), the
`E2E_BILLING_EMAIL` environment secret and local environment variable, and that the organization settings keep their
applied values after destroy.

#### Scenario: Contributor sets up the billing contact

- **WHEN** a developer follows the README prerequisites
- **THEN** they add a verified primary billing contact to the test organization and set `E2E_BILLING_EMAIL` to it

### Requirement: Verification asserts secret scanning

The fixture SHALL enable `secret_scanning` and `secret_scanning_push_protection` on one public repository, and
`tests/verify_e2e.py` SHALL assert through the GitHub API that both are enabled on it. The e2e organization is on
the free plan, where public repositories get both features at no cost.

#### Scenario: Public fixture repository has secret scanning

- **WHEN** verification runs after a successful apply
- **THEN** the repository configured with both keys reports secret scanning and push protection as enabled
