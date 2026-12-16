## Context

`pull_request` is mapped in two places: `modules/repository/main.tf` (repository rulesets, typed input
in `variables.tf`) and root `main.tf` (organization rulesets, untyped decoded YAML). Both need the new
argument. Inside the typed object an omitted attribute exists and is `null`, so
`lookup(parameters, key, fallback)` returns `null` and not the fallback (the trap already described
next to `required_checks` in `modules/repository/variables.tf`).

## Goals / Non-Goals

**Goals:**

- Same YAML key for repository and organization rulesets
- Every existing ruleset plans with no diff

**Non-Goals:**

- Other `pull_request` parameters, new rule types, the repository-level `allow_*_merge` settings
- An e2e fixture entry
- Raising the provider constraint (6.10.0 added the attribute, the floor is 6.12.0)

## Decisions

### 1. Provider schema: Optional and Computed, no schema default

Read with `terraform providers schema -json` against provider 6.13.0, for both
`github_repository_ruleset` and `github_organization_ruleset`, on the `pull_request` block:

```json
"allowed_merge_methods": { "type": ["list", "string"], "optional": true, "computed": true }
```

The attribute is Optional and Computed. The provider source (`github/resource_github_repository_ruleset.go`)
sets `MinItems: 1`, a `StringInSlice(merge, squash, rebase)` element validation and no `Default`. The
provider's expand function turns an unset value into an empty list, and the flatten function writes
back whatever GitHub returns.

Consequences:

- A null in configuration means "not managed": for an existing ruleset Terraform keeps the value in
  state, so there is no diff whatever the ruleset currently allows; for a new ruleset GitHub applies
  its own default, all three methods.
- An empty list is rejected by the provider (`MinItems: 1`), so it is rejected by validate-config too.

### 2. Unset is passed as null, not as `["merge", "squash", "rebase"]`

The issue proposed defaulting to all three methods. Because the attribute is Computed, a null already
leaves state untouched, so the default adds nothing for a new ruleset (GitHub's default is the same)
and can only cause a diff: on any existing ruleset whose live methods are not the full set (restricted
in the UI, or created with another tool) the default would plan a change nobody asked for. That
breaks the requirement that existing rulesets plan with no diff. Null is also exactly what the module
did before this change.

**Trade-off, documented:** because unset means "not managed", deleting `allowed_merge_methods` from YAML
does not lift an earlier restriction. To lift it, set all three methods explicitly. This is written in
the spec, `AGENTS.md` and the skill.

**Alternative considered:** default `["merge", "squash", "rebase"]` as in the issue. Rejected for the
reason above.

### 3. Passing the value

- Repository rulesets: `allowed_merge_methods = optional(list(string))` in the typed `parameters`
  object. No `[]` default (unlike `required_reviewers`): the argument is a plain attribute, not a
  `for_each`, so a null is safe and is what must reach the provider. The resource argument reads
  `pull_request.value.parameters.allowed_merge_methods` directly, because inside the typed object the
  attribute always exists.
- Organization rulesets read untyped YAML: `lookup(pull_request.value.parameters, "allowed_merge_methods", null)`.
  An explicit `allowed_merge_methods:` with no value decodes to null and behaves like an omitted key.
- `yaml-config.tf` does not normalise rule parameters (it only reads `required_reviewers` to collect
  team slugs), so the new key reaches both paths unchanged.

### 4. Validation

`validate-config.py` checks a list that is not empty, holds only strings, only `merge`, `squash` or
`rebase`, and has no duplicates. Every message names the ruleset and the offending value. The check
sits next to `validate_required_reviewers` and runs from the same hook that both `validate_rulesets`
and the inline `rules` override of a template entry already call, so both paths are covered. The hook
is renamed `validate_rule_pull_request` because it now validates more than reviewers.

There is no unknown-key check for `pull_request` parameters (the unknown-key warnings cover group and
repository entries only), so nothing else needs the new key.

## Risks / Trade-offs

- **Removing the key does not lift a restriction** (decision 2). Documented.
- **Provider validates too**: the provider also rejects an empty list and unknown methods at plan time;
  validate-config only moves the error earlier and names the ruleset.
- **GitHub default may change**: not our concern, a null defers to GitHub.
