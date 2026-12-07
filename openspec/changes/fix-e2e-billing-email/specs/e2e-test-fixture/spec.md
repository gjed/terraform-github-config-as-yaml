# Spec Delta

## ADDED Requirements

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

## MODIFIED Requirements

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
