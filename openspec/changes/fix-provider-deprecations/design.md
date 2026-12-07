## Context

The facts below come from `integrations/terraform-provider-github` v6.13.0.

- `github_team_settings.notify` is top-level, `Optional`, defaults to `false`, and has
  `ConflictsWith` against `review_request_delegation.0.notify`. Read writes the value to whichever
  location the existing state uses. Update sends `notify` when the top-level value or the nested
  value is true.
- `selected_repository_ids` on the org secret resources is `Optional`, not `Computed`. Create and
  Update send it with the secret, and send an empty list when it is unset. Read refreshes it only
  when state already holds a non-empty value.
- `github_actions_organization_secret_repositories` (and the Dependabot equivalent) takes
  `secret_name` and a required `selected_repository_ids`. Create and Update call "set selected
  repositories", and Delete sets an empty list.

## Decisions

### Team `notify`: move the attribute, accept one in-place update

Existing state for a team with `notify: true` holds the nested value `true` and top-level `false`.
Moving the attribute plans an in-place update: top-level `notify` false to true and nested `notify`
true to false. Update resolves `notify` from the top-level value, so GitHub receives `true` and the
setting never flips. A team with `notify: false` plans no change. After the apply Read stores the
value at the top level.

### Org secrets: ignore `selected_repository_ids` on the secret resources

Removing the attribute from the configuration plans `selected_repository_ids = [...] -> null`. That
update sends the secret with no repository IDs, so selected repositories lose access until the
`_repositories` resource runs, and for good if the apply fails in between. With
`ignore_changes = [selected_repository_ids]` Terraform keeps the prior state value, so the secret
plans no change after an upgrade, and the `_repositories` resource is created with the IDs already
set on GitHub, which is a no-op.

The ignore stays on while the attribute exists. When the provider removes it, the `lifecycle` entry
goes in the same change that raises the provider constraint.

### One `_repositories` resource per selected secret

The `for_each` keys are the secret names, filtered to `visibility == "selected"`, so `all` and
`private` secrets get no `_repositories` resource. `secret_name` references the secret resource
for ordering. The repository ID resolution and filter are the ones the secret resource used, so an
unmanaged repository name still fails in the secret's precondition.

Not using `replace_triggered_by` on the `_repositories` resources: replacing them clears access
before it is set again on every secret change.

### Variables are unchanged

`github_actions_organization_variable.selected_repository_ids` is not deprecated.

## Risks

- A selected secret created after the upgrade has no repository IDs in state. A later change to its
  value sends an update without repository IDs. This is how the provider pairs the two resources,
  and the next plan shows any difference the `_repositories` resource then finds.
- Changing a secret from `selected` to `all` or `private` destroys its `_repositories` resource,
  which sets an empty list on GitHub.
