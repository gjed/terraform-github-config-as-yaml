## 1. Provider constraint

- [ ] 1.1 Confirm `allowed_merge_methods` exists on both ruleset resources (provider schema read, 6.13.0;
  the attribute is Optional and Computed); no floor change needed

## 2. Terraform

- [ ] 2.1 Add `allowed_merge_methods = optional(list(string))` to the typed `rulesets` variable in
  `modules/repository/variables.tf`
- [ ] 2.2 Pass it in the `pull_request` block of `modules/repository/main.tf`
- [ ] 2.3 Pass it in the `pull_request` block of `github_organization_ruleset` in `main.tf`
- [ ] 2.4 Check `yaml-config.tf` for rule parameter normalisation (none; the key survives)
- [ ] 2.5 Add `tests/ruleset_merge_methods.tftest.hcl` and its fixture: the value reaches the planned block for a
  repository and an organization ruleset, and an unset value changes nothing

## 3. Validation

- [ ] 3.1 Validate `allowed_merge_methods` in `scripts/validate-config.py` for rulesets and template overrides
- [ ] 3.2 Add `tests/test_validate_allowed_merge_methods.py`

## 4. Documentation

- [ ] 4.1 `config/ruleset/default-rulesets.yml` commented example
- [ ] 4.2 `AGENTS.md`
- [ ] 4.3 `skills/ruleset-authoring/SKILL.md`
- [ ] 4.4 `wiki/Configuration-Reference.md` is edited in the wiki repository after release, not in this PR

## 5. Verification

- [ ] 5.1 `terraform fmt -check -recursive`, `terraform validate`, `terraform test`
- [ ] 5.2 Full pytest suite and `pre-commit run --all-files`
