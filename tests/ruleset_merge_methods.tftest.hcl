# Offline tests for allowed_merge_methods on the pull_request rule (#115).
# mock_provider keeps every run offline: no GITHUB_TOKEN and no organization are needed.
# Run from the repository root with: terraform init -backend=false && terraform test
#
# The provider attribute is Optional and Computed, so an unset value is passed as null and the
# provider fills it from the live ruleset: a null in configuration keeps the live value, which is why
# existing rulesets show no diff. A plan leaves it unknown and a condition cannot read an unknown
# value, so these runs apply against mock_provider, which fills a computed list with an empty one.
# A default forced by the module would show up as the full list of three methods instead.

mock_provider "github" {}

run "organization_rulesets" {
  command = apply

  variables {
    config_path = "./tests/terraform/fixtures/ruleset-merge-methods/config"
  }

  assert {
    condition     = github_organization_ruleset.this["org-merge-only"].rules[0].pull_request[0].allowed_merge_methods == tolist(["merge"])
    error_message = "allowed_merge_methods = [merge] must reach the planned org pull_request block."
  }

  assert {
    condition     = github_organization_ruleset.this["org-merge-only"].rules[0].pull_request[0].required_approving_review_count == 0
    error_message = "The other pull_request parameters must be unchanged when allowed_merge_methods is set."
  }

  assert {
    condition     = github_organization_ruleset.this["org-unset"].rules[0].pull_request[0].required_approving_review_count == 1 && github_organization_ruleset.this["org-unset"].rules[0].pull_request[0].dismiss_stale_reviews_on_push == false && github_organization_ruleset.this["org-unset"].rules[0].pull_request[0].required_review_thread_resolution == false
    error_message = "An org ruleset that does not set allowed_merge_methods must keep its other parameters as before."
  }

  assert {
    condition     = length(github_organization_ruleset.this["org-unset"].rules[0].pull_request[0].allowed_merge_methods) == 0
    error_message = "An unset allowed_merge_methods must not be forced to a list, so existing org rulesets show no diff."
  }

  assert {
    condition     = length(github_organization_ruleset.this["org-null"].rules[0].pull_request[0].allowed_merge_methods) == 0
    error_message = "An explicit null allowed_merge_methods must behave like an omitted key."
  }
}

# The repository rulesets reach the typed variable of the module, so the repository path is planned
# directly with the same parameters the fixture's YAML carries.
run "repository_ruleset_set" {
  command = apply

  module {
    source = "./modules/repository"
  }

  variables {
    name        = "fixture"
    description = "fixture"
    rulesets = {
      merge-only = {
        target      = "branch"
        enforcement = "active"
        conditions  = { ref_name = { include = ["refs/heads/production"], exclude = [] } }
        rules = [{
          type       = "pull_request"
          parameters = { required_approving_review_count = 0, allowed_merge_methods = ["merge"] }
        }]
      }
    }
  }

  assert {
    condition     = github_repository_ruleset.this["merge-only"].rules[0].pull_request[0].allowed_merge_methods == tolist(["merge"])
    error_message = "allowed_merge_methods = [merge] must reach the planned repository pull_request block."
  }

  assert {
    condition     = github_repository_ruleset.this["merge-only"].rules[0].pull_request[0].required_approving_review_count == 0
    error_message = "The other pull_request parameters must be unchanged when allowed_merge_methods is set."
  }
}

run "repository_ruleset_multiple_methods" {
  command = apply

  module {
    source = "./modules/repository"
  }

  variables {
    name        = "fixture"
    description = "fixture"
    rulesets = {
      feature = {
        target      = "branch"
        enforcement = "active"
        conditions  = { ref_name = { include = ["refs/heads/devel"], exclude = [] } }
        rules = [{
          type       = "pull_request"
          parameters = { allowed_merge_methods = ["squash", "rebase"] }
        }]
      }
    }
  }

  assert {
    condition     = github_repository_ruleset.this["feature"].rules[0].pull_request[0].allowed_merge_methods == tolist(["squash", "rebase"])
    error_message = "Several methods must reach the planned block in the given order."
  }
}

run "repository_ruleset_unset" {
  command = apply

  module {
    source = "./modules/repository"
  }

  variables {
    name        = "fixture"
    description = "fixture"
    rulesets = {
      unset = {
        target      = "branch"
        enforcement = "active"
        conditions  = { ref_name = { include = ["~DEFAULT_BRANCH"], exclude = [] } }
        rules = [{
          type       = "pull_request"
          parameters = { required_approving_review_count = 1 }
        }]
      }
      no-parameters-key = {
        target      = "branch"
        enforcement = "active"
        conditions  = { ref_name = { include = ["refs/heads/release"], exclude = [] } }
        rules = [{
          type       = "pull_request"
          parameters = { allowed_merge_methods = null }
        }]
      }
    }
  }

  assert {
    condition     = github_repository_ruleset.this["unset"].rules[0].pull_request[0].required_approving_review_count == 1
    error_message = "A repository ruleset that does not set allowed_merge_methods must keep its other parameters as before."
  }

  assert {
    condition     = length(github_repository_ruleset.this["unset"].rules[0].pull_request[0].allowed_merge_methods) == 0
    error_message = "An unset allowed_merge_methods must not be forced to a list, so existing rulesets show no diff."
  }

  assert {
    condition     = length(github_repository_ruleset.this["no-parameters-key"].rules[0].pull_request[0].allowed_merge_methods) == 0
    error_message = "An explicit null allowed_merge_methods must behave like an omitted key."
  }
}
