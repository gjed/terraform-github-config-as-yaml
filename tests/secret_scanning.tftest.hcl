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
