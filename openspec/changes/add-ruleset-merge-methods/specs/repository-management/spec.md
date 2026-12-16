## ADDED Requirements

### Requirement: Ruleset Allowed Merge Methods

The system SHALL support `allowed_merge_methods` on the `pull_request` rule of repository and organization
rulesets, passing it to the provider attribute of the same name. The value SHALL be a non-empty list of unique
strings, each one of `merge`, `squash` or `rebase`. When it is omitted or null, the system SHALL pass no value.

#### Scenario: Merge commit only

- **GIVEN** a repository ruleset has a `pull_request` rule with `allowed_merge_methods: ["merge"]`
- **WHEN** `terraform plan` is executed
- **THEN** the planned `pull_request` block has `allowed_merge_methods` equal to `["merge"]`

#### Scenario: Unset keeps today's behavior

- **GIVEN** a ruleset has a `pull_request` rule that does not set `allowed_merge_methods`, or sets it to
  null
- **WHEN** `terraform plan` is executed
- **THEN** the plan succeeds
- **AND** no value is passed for `allowed_merge_methods`, so a ruleset that exists already shows no diff
  for it
- **AND** a new ruleset gets GitHub's default of all three methods, and removing the key from a ruleset that
  already restricts the methods does not lift the restriction (list all three methods to do that)

#### Scenario: Invalid value rejected

- **GIVEN** a ruleset sets `allowed_merge_methods` to a value that is not a list, an empty list, a list
  with a method other than `merge`, `squash` or `rebase`, a list with a non-string entry, or a list
  with a duplicate entry
- **WHEN** `scripts/validate-config.py` is run
- **THEN** it reports an error naming the ruleset and the offending value
- **AND** the same check applies to the inline `rules` override of a template entry in a group or
  repository `rulesets:` list
