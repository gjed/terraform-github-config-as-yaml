## ADDED Requirements

### Requirement: Organization Ruleset Allowed Merge Methods

Organization rulesets SHALL support `allowed_merge_methods` on the `pull_request` rule with the same
shape, defaults and validation as repository rulesets (see the `repository-management` requirement
"Ruleset Allowed Merge Methods").

#### Scenario: Org ruleset restricts merge methods

- **GIVEN** an org-scoped ruleset has a `pull_request` rule with `allowed_merge_methods: ["merge"]`
- **AND** the subscription tier supports organization rulesets
- **WHEN** `terraform plan` is executed
- **THEN** the planned `github_organization_ruleset` `pull_request` block has `allowed_merge_methods`
  equal to `["merge"]`

#### Scenario: Org ruleset without the key

- **GIVEN** an org-scoped ruleset has a `pull_request` rule that does not set `allowed_merge_methods`
- **WHEN** `terraform plan` is executed
- **THEN** no value is passed for `allowed_merge_methods`

#### Scenario: Org ruleset with an invalid value

- **GIVEN** an org-scoped ruleset sets `allowed_merge_methods: ["fast-forward"]`
- **WHEN** `scripts/validate-config.py` is run
- **THEN** it reports an error naming the ruleset and the value `fast-forward`
