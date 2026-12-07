## 1. Org-level gating (#106)

- [x] 1.1 Drop `ghas_settings_enabled`, shrink `enterprise_only_keys` to `members_can_create_internal_repositories`
  and update the key comments in `main.tf`; verify with a `terraform test` on `free`, `team` and `enterprise`.
- [x] 1.2 Shrink `ENTERPRISE_ONLY_SETTINGS` in `scripts/validate-config.py` and warn when
  `advanced_security_enabled_for_new_repositories: true` is set on a non-enterprise tier; verify with pytest.
- [x] 1.3 Document the new gating in `docs/CONFIGURATION.md` and the `settings:` example in `config/config.yml`.

## 2. Repository-level keys (#107)

- [x] 2.1 Merge `secret_scanning` and `secret_scanning_push_protection` in `yaml-config.tf`, pass them from
  `main.tf` and add the module inputs and the dynamic `security_and_analysis` block; verify with a
  `terraform test` on public, private and unset repositories.
- [x] 2.2 Accept the keys in `scripts/validate-config.py` with type checks and a private/internal license
  warning; verify with pytest.
- [x] 2.3 Document the keys in `docs/CONFIGURATION.md`, `config/group/default-groups.yml`, `README.md` and
  `AGENTS.md`.

## 3. E2E

- [x] 3.1 Enable both keys on one public repository in `tests/e2e/config/repository/test-repos.yml`, add
  `verify_secret_scanning` to `tests/verify_e2e.py` and a row in `tests/e2e/README.md`; verify the e2e
  configuration passes `validate-config.py` and `terraform validate`.

## Workflow follow-up

- Archive the change in the same pull request.
