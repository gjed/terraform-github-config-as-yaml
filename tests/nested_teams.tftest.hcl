# Offline regression test for nested teams whose siblings define different keys (#118).
# mock_provider keeps every run offline: no GITHUB_TOKEN and no organization are needed.
# Run from the repository root with: terraform init -backend=false && terraform test

mock_provider "github" {}

run "heterogeneous_sibling_teams" {
  command = plan

  variables {
    config_path = "./tests/terraform/fixtures/nested-teams-heterogeneous/config"
  }

  assert {
    condition     = output.team_count == 7
    error_message = "All seven teams must be planned when sibling teams define different keys."
  }

  assert {
    condition     = toset(keys(module.teams_level_1)) == toset(["dev-team-1", "ai-automation", "explicit-null"])
    error_message = "Child teams with different keys must all be planned at tier 1."
  }

  assert {
    condition     = toset(keys(module.teams_level_2)) == toset(["dev-team-1-api", "dev-team-1-web"])
    error_message = "Grandchild teams with different keys must all be planned at tier 2."
  }

  assert {
    condition     = local.all_teams["ai-automation"].maintainers == [] && local.all_teams["ai-automation"].parent_slug == "developers"
    error_message = "A child team without maintainers must default to an empty list under its parent."
  }

  assert {
    condition     = local.all_teams["dev-team-1-web"].parent_slug == "dev-team-1" && local.all_teams["dev-team-1-web"].privacy == "closed"
    error_message = "A grandchild team with only a description must keep its parent and default privacy."
  }
}
