## 1. Team settings

- [x] 1.1 Read the provider schema and Read/Update for `notify` at v6.13.0
- [ ] 1.2 Set the top-level `notify` in `modules/team/main.tf`, keeping the module input and default

## 2. Org secrets

- [x] 2.1 Read the secret and `_repositories` resources at v6.13.0 to see what an unset
  `selected_repository_ids` sends
- [ ] 2.2 Remove `selected_repository_ids` from the Actions and Dependabot org secrets and add
  `ignore_changes` for it
- [ ] 2.3 Add the `_repositories` resources for secrets with `visibility: selected`

## 3. Tests

- [ ] 3.1 Cover `selected`, `all` and `private` for both secret types in `tests/secrets.tftest.hcl`
- [ ] 3.2 Prove offline that the first plan after an upgrade leaves the secret unchanged

## 4. Docs

- [ ] 4.1 Add the upgrade note to `docs/CONFIGURATION.md` and `AGENTS.md`
