# Tasks

## 1. Billing email injection

- [ ] 1.1 Replace the committed address in `tests/e2e/config/config.yml` with a placeholder
- [ ] 1.2 Add `tests/e2e/render-config.sh` (fail fast, never print the value) and the `config_path` variable
- [ ] 1.3 Render in `tests/e2e/Makefile` before init, validate, plan and destroy

## 2. Destroy

- [ ] 2.1 Add `tests/e2e/forget-org-settings.sh` and call it from the Makefile `destroy` target

## 3. Workflow

- [ ] 3.1 Add `E2E_BILLING_EMAIL` to the job environment and the fail-fast step
- [ ] 3.2 Render the config before `terraform init` and forget the org settings before `terraform destroy`

## 4. Documentation

- [ ] 4.1 Update `docs/CONFIGURATION.md` and the `settings:` comments in `config/config.yml`
- [ ] 4.2 Update `tests/e2e/README.md`
