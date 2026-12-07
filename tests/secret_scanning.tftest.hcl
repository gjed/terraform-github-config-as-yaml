# Plan-only regression tests for secret scanning (#106 org level, #107 repository level).
# mock_provider keeps every run offline: no GITHUB_TOKEN and no organization are needed.
# Run from the repository root with: terraform init -backend=false && terraform test

mock_provider "github" {}

# Secret scanning is free on public repositories on every plan, so the two keys are not gated on the
# tier. advanced_security_enabled_for_new_repositories is passed through too: the key being written
# is the opt-in, and validate-config.py warns when it needs a license the module cannot see.
# Only members_can_create_internal_repositories stays Enterprise-only.
run "org_settings_free" {
  command = plan

  variables {
    config_path = "./tests/terraform/fixtures/secret-scanning-org-free/config"
  }

  assert {
    condition     = github_organization_settings.this[0].secret_scanning_enabled_for_new_repositories == true && github_organization_settings.this[0].secret_scanning_push_protection_enabled_for_new_repositories == true
    error_message = "The secret scanning org keys must be passed through on the free tier."
  }

  assert {
    condition     = github_organization_settings.this[0].advanced_security_enabled_for_new_repositories == true
    error_message = "advanced_security_enabled_for_new_repositories must be passed through on the free tier."
  }

  assert {
    condition     = github_organization_settings.this[0].members_can_create_internal_repositories == null
    error_message = "members_can_create_internal_repositories must be dropped on the free tier."
  }

  assert {
    condition     = output.organization_settings_warnings != null && join(",", output.organization_settings_warnings.settings) == "members_can_create_internal_repositories" && output.organization_settings_warnings.tier == "free"
    error_message = "Only members_can_create_internal_repositories should be listed in the warnings output."
  }
}

run "org_settings_team" {
  command = plan

  variables {
    config_path = "./tests/terraform/fixtures/secret-scanning-org-team/config"
  }

  assert {
    condition     = github_organization_settings.this[0].secret_scanning_enabled_for_new_repositories == true && github_organization_settings.this[0].secret_scanning_push_protection_enabled_for_new_repositories == true
    error_message = "The secret scanning org keys must be passed through on the team tier."
  }

  assert {
    condition     = github_organization_settings.this[0].advanced_security_enabled_for_new_repositories == true
    error_message = "advanced_security_enabled_for_new_repositories must be passed through on the team tier."
  }

  assert {
    condition     = github_organization_settings.this[0].members_can_create_internal_repositories == null
    error_message = "members_can_create_internal_repositories must be dropped on the team tier."
  }

  assert {
    condition     = output.organization_settings_warnings != null && join(",", output.organization_settings_warnings.settings) == "members_can_create_internal_repositories"
    error_message = "Only members_can_create_internal_repositories should be listed in the warnings output."
  }
}

run "org_settings_enterprise" {
  command = plan

  variables {
    config_path = "./tests/terraform/fixtures/secret-scanning-org-enterprise/config"
  }

  assert {
    condition     = github_organization_settings.this[0].secret_scanning_enabled_for_new_repositories == true && github_organization_settings.this[0].secret_scanning_push_protection_enabled_for_new_repositories == true && github_organization_settings.this[0].advanced_security_enabled_for_new_repositories == true
    error_message = "All three secret scanning org keys must be passed through on the enterprise tier."
  }

  assert {
    condition     = github_organization_settings.this[0].members_can_create_internal_repositories == true
    error_message = "members_can_create_internal_repositories must be applied on the enterprise tier."
  }

  assert {
    condition     = output.organization_settings_warnings == null
    error_message = "Nothing is skipped on the enterprise tier."
  }
}

# Repository keys merge like the other scalar settings (repository value, else merged group value)
# but default to null, so an absent key leaves the setting unmanaged instead of forcing false.
run "repository_keys_merge" {
  command = plan

  variables {
    config_path = "./tests/terraform/fixtures/secret-scanning-repos/config"
  }

  assert {
    condition     = local.repositories["public-both"].secret_scanning == true && local.repositories["public-both"].secret_scanning_push_protection == true
    error_message = "public-both should take both keys from its group."
  }

  assert {
    condition     = local.repositories["private-both"].secret_scanning == true && local.repositories["private-both"].secret_scanning_push_protection == true
    error_message = "private-both should take both keys from its group."
  }

  assert {
    condition     = local.repositories["unmanaged"].secret_scanning == null && local.repositories["unmanaged"].secret_scanning_push_protection == null
    error_message = "A repository without the keys must get null, not false."
  }

  assert {
    condition     = local.repositories["override-off"].secret_scanning == false && local.repositories["override-off"].secret_scanning_push_protection == true
    error_message = "The repository value must override the group value, and the other key must keep the group value."
  }

  assert {
    condition     = local.repositories["push-protection-only"].secret_scanning == null && local.repositories["push-protection-only"].secret_scanning_push_protection == true
    error_message = "An unset key must stay null at the YAML level; the pairing happens in the module."
  }

  assert {
    condition     = local.repositories["later-group-wins"].secret_scanning == true && local.repositories["later-group-wins"].visibility == "private"
    error_message = "The last group's values apply when groups are merged."
  }
}

# The block is rendered in the module, so these runs plan it directly. apply with mock_provider gives
# the computed security_and_analysis list its mock value when no block is configured.
run "public_repository_with_both_keys" {
  command = apply

  module {
    source = "./modules/repository"
  }

  variables {
    name                            = "fixture"
    description                     = "fixture"
    visibility                      = "public"
    secret_scanning                 = true
    secret_scanning_push_protection = true
  }

  assert {
    condition     = length(github_repository.this.security_and_analysis) == 1
    error_message = "A public repository with both keys must render one security_and_analysis block."
  }

  assert {
    condition     = github_repository.this.security_and_analysis[0].secret_scanning[0].status == "enabled" && github_repository.this.security_and_analysis[0].secret_scanning_push_protection[0].status == "enabled"
    error_message = "Both settings must be enabled."
  }

  # GitHub rejects advanced_security on public repositories, and code_security is not exposed.
  assert {
    condition     = length(github_repository.this.security_and_analysis[0].advanced_security) == 0 && length(github_repository.this.security_and_analysis[0].code_security) == 0
    error_message = "advanced_security and code_security must never be rendered."
  }
}

run "private_repository_with_keys" {
  command = apply

  module {
    source = "./modules/repository"
  }

  variables {
    name                            = "fixture"
    description                     = "fixture"
    visibility                      = "private"
    secret_scanning                 = true
    secret_scanning_push_protection = false
  }

  assert {
    condition     = github_repository.this.security_and_analysis[0].secret_scanning[0].status == "enabled" && github_repository.this.security_and_analysis[0].secret_scanning_push_protection[0].status == "disabled"
    error_message = "A private repository takes the keys as written, and setting both decouples them."
  }

  assert {
    condition     = length(github_repository.this.security_and_analysis[0].advanced_security) == 0
    error_message = "advanced_security must never be rendered."
  }
}

run "repository_without_keys" {
  command = apply

  module {
    source = "./modules/repository"
  }

  variables {
    name        = "fixture"
    description = "fixture"
    visibility  = "public"
  }

  assert {
    condition     = length(github_repository.this.security_and_analysis) == 0
    error_message = "A repository without the keys must not render a security_and_analysis block."
  }
}

# The provider writes both settings into state, so a one-sided block would plan a removal of the other
# on every run (provider issue 3177). The unset key follows the set one instead of being forced off.
run "unset_key_follows_the_set_one" {
  command = apply

  module {
    source = "./modules/repository"
  }

  variables {
    name                            = "fixture"
    description                     = "fixture"
    visibility                      = "public"
    secret_scanning_push_protection = true
  }

  assert {
    condition     = github_repository.this.security_and_analysis[0].secret_scanning[0].status == "enabled" && github_repository.this.security_and_analysis[0].secret_scanning_push_protection[0].status == "enabled"
    error_message = "Setting only push protection must enable both settings."
  }
}

# Push protection does not run without secret scanning. An effective secret_scanning of false wins over
# a push protection of true, for example when a repository overrides only secret_scanning in a group
# that sets both keys.
run "push_protection_is_off_while_secret_scanning_is_off" {
  command = apply

  module {
    source = "./modules/repository"
  }

  variables {
    name                            = "fixture"
    description                     = "fixture"
    visibility                      = "public"
    secret_scanning                 = false
    secret_scanning_push_protection = true
  }

  assert {
    condition     = github_repository.this.security_and_analysis[0].secret_scanning[0].status == "disabled" && github_repository.this.security_and_analysis[0].secret_scanning_push_protection[0].status == "disabled"
    error_message = "Push protection must not be rendered enabled while secret scanning is disabled."
  }
}

run "disabling_one_key_disables_both" {
  command = apply

  module {
    source = "./modules/repository"
  }

  variables {
    name            = "fixture"
    description     = "fixture"
    visibility      = "public"
    secret_scanning = false
  }

  assert {
    condition     = github_repository.this.security_and_analysis[0].secret_scanning[0].status == "disabled" && github_repository.this.security_and_analysis[0].secret_scanning_push_protection[0].status == "disabled"
    error_message = "Setting only secret_scanning to false must disable both settings, never force push protection on."
  }
}
