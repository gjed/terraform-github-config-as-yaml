variable "name" {
  description = "Repository name"
  type        = string
}

variable "description" {
  description = "Repository description"
  type        = string
}

variable "visibility" {
  description = "Repository visibility (public, private, or internal)"
  type        = string
  default     = "private"

  validation {
    condition     = contains(["public", "private", "internal"], var.visibility)
    error_message = "Visibility must be public, private, or internal."
  }
}

variable "archive_on_destroy" {
  description = <<-EOT
    Archive the repository instead of permanently deleting it on destroy.

    Defaults to true: when a repository leaves Terraform's view (removed from config or via
    `terraform state rm`), the GitHub provider archives it rather than deleting it. Set to false
    only for throwaway repositories (e.g. the e2e test fixture) that must be hard-deleted on teardown.
  EOT
  type        = bool
  default     = true
}

variable "has_wiki" {
  description = "Enable repository wiki"
  type        = bool
  default     = false
}

variable "has_issues" {
  description = "Enable repository issues"
  type        = bool
  default     = false
}

variable "has_projects" {
  description = "Enable repository projects"
  type        = bool
  default     = false
}

variable "has_discussions" {
  description = "Enable repository discussions"
  type        = bool
  default     = false
}

variable "allow_merge_commit" {
  description = "Allow merge commits"
  type        = bool
  default     = true
}

variable "allow_squash_merge" {
  description = "Allow squash merges"
  type        = bool
  default     = true
}

variable "allow_rebase_merge" {
  description = "Allow rebase merges"
  type        = bool
  default     = true
}

variable "delete_branch_on_merge" {
  description = "Automatically delete head branch after merging"
  type        = bool
  default     = false
}

variable "allow_auto_merge" {
  description = "Allow auto-merge on pull requests"
  type        = bool
  default     = false
}

variable "allow_update_branch" {
  description = "Always suggest updating pull request branches"
  type        = bool
  default     = false
}

variable "web_commit_signoff_required" {
  description = "Require contributors to sign off on web-based commits"
  type        = bool
  default     = false
}

variable "vulnerability_alerts" {
  description = "Enable security alerts for vulnerable dependencies"
  type        = bool
  default     = true
}

variable "secret_scanning" {
  description = <<-EOT
    Enable secret scanning. Null leaves the setting unmanaged.

    Free on public repositories. Private and internal repositories need a GitHub Secret Protection
    license, without which the apply fails. When only one of secret_scanning and
    secret_scanning_push_protection is set, the other takes the same value. Push protection is never
    enabled while secret scanning is disabled.
  EOT
  type        = bool
  default     = null
}

variable "secret_scanning_push_protection" {
  description = <<-EOT
    Enable secret scanning push protection. Null leaves the setting unmanaged.

    Same licensing as secret_scanning. When only one of the two is set, the other takes the same value.
  EOT
  type        = bool
  default     = null
}

variable "topics" {
  description = "Repository topics"
  type        = list(string)
  default     = []
}

variable "auto_init" {
  description = "Initialize repository with README"
  type        = bool
  default     = false
}

variable "gitignore_template" {
  description = "Gitignore template to use"
  type        = string
  default     = null
}

variable "license_template" {
  description = "License template to use"
  type        = string
  default     = null
}

variable "homepage_url" {
  description = "URL of a page describing the project"
  type        = string
  default     = null
}

variable "teams" {
  description = "Map of team slugs to their permission level (pull, triage, push, maintain, admin)"
  type        = map(string)
  default     = {}
}

variable "collaborators" {
  description = "Map of GitHub usernames to their permission level (pull, triage, push, maintain, admin)"
  type        = map(string)
  default     = {}
}

variable "rulesets" {
  description = "Map of repository rulesets to apply"
  type = map(object({
    target      = string
    enforcement = string
    conditions = object({
      ref_name = object({
        include = list(string)
        exclude = list(string)
      })
    })
    rules = list(object({
      type    = string
      enabled = optional(bool, true)
      parameters = optional(object({
        required_approving_review_count   = optional(number)
        dismiss_stale_reviews_on_push     = optional(bool)
        require_code_owner_review         = optional(bool)
        require_last_push_approval        = optional(bool)
        required_review_thread_resolution = optional(bool)
        # Left null when unset: the provider attribute is Optional and Computed, so a
        # null keeps the live value instead of forcing the full set of methods.
        allowed_merge_methods = optional(list(string))
        # Teams that must approve changes to matching files. A reviewer is given by
        # numeric `id` or by team `slug`, resolved through var.team_ids. Defaults to
        # [] for the same null-in-for_each reason as required_checks below.
        required_reviewers = optional(list(object({
          reviewer = object({
            id   = optional(number)
            slug = optional(string)
            type = optional(string, "Team")
          })
          file_patterns     = list(string)
          minimum_approvals = number
        })), [])
        # Defaults to [] rather than being left unset. Inside a typed object the
        # attribute always exists, so lookup(parameters, "required_checks", [])
        # returns null instead of its fallback, and a null cannot be used in
        # for_each — any ruleset declaring required_status_checks without listing
        # checks would fail at plan time.
        required_checks = optional(list(object({
          context        = string
          integration_id = optional(number)
        })), [])
        strict_required_status_checks_policy = optional(bool)
        do_not_enforce_on_create             = optional(bool)
        update_allows_fetch_and_merge        = optional(bool)
        required_deployment_environments     = optional(list(string))
        operator                             = optional(string)
        pattern                              = optional(string)
        name                                 = optional(string)
        negate                               = optional(bool)
      }))
    }))
    bypass_actors = optional(list(object({
      actor_id    = number
      actor_type  = string
      bypass_mode = optional(string)
    })))
  }))
  default = {}
}

variable "team_ids" {
  description = "Map of team slug to team ID, used to resolve ruleset required_reviewers given by slug"
  type        = map(string)
  default     = {}
}

variable "actions" {
  description = "GitHub Actions permissions configuration for the repository"
  type = object({
    # Enable/disable Actions for this repository
    enabled = optional(bool, true)

    # Which actions are allowed to run: all, local_only, selected
    allowed_actions = optional(string, "all")

    # Configuration when allowed_actions is "selected"
    allowed_actions_config = optional(object({
      github_owned_allowed = optional(bool, true)
      verified_allowed     = optional(bool, true)
      patterns_allowed     = optional(list(string), [])
    }))
  })
  default = null

  validation {
    condition     = var.actions == null || contains(["all", "local_only", "selected"], coalesce(var.actions.allowed_actions, "all"))
    error_message = "allowed_actions must be 'all', 'local_only', or 'selected'."
  }
}
variable "webhooks" {
  description = "Map of repository webhooks to create"
  type = map(object({
    url          = string
    content_type = optional(string, "json")
    secret       = optional(string)
    events       = list(string)
    active       = optional(bool, true)
    insecure_ssl = optional(bool, false)
  }))
  default = {}
}

# Values are resolved from env:VAR_NAME by the root module (yaml-config.tf) before reaching here.
# source is the env reference, used only in precondition messages.
variable "secrets" {
  description = "Repository Actions and Dependabot secrets to create, keyed by secret name"
  type = object({
    actions = optional(map(object({
      value  = optional(string)
      source = optional(string)
    })), {})
    dependabot = optional(map(object({
      value  = optional(string)
      source = optional(string)
    })), {})
  })
  default = {}
}

variable "variables" {
  description = "Repository Actions variables to create, keyed by variable name"
  type = object({
    actions = optional(map(object({
      value = optional(string)
    })), {})
  })
  default = {}
}

variable "user_ids" {
  description = "Map of user login to user ID, used to resolve environment reviewers given by login"
  type        = map(string)
  default     = {}
}

# Secret values are resolved from env:VAR_NAME by the root module (yaml-config.tf) before reaching here.
# source is the env reference, used only in precondition messages.
variable "environments" {
  description = "Repository environments to create, keyed by environment name"
  type = map(object({
    wait_timer          = optional(number, 0)
    can_admins_bypass   = optional(bool, true)
    prevent_self_review = optional(bool, false)
    # Users by login and teams by slug, resolved through var.user_ids and var.team_ids.
    reviewers = optional(object({
      users = optional(list(string), [])
      teams = optional(list(string), [])
    }), {})
    # protected_branches and custom_branch_policies are mutually exclusive; the patterns
    # require custom_branch_policies. Enforced by preconditions on the environment resource.
    deployment_branch_policy = optional(object({
      protected_branches     = optional(bool, false)
      custom_branch_policies = optional(bool, false)
      branch_patterns        = optional(list(string), [])
      tag_patterns           = optional(list(string), [])
    }), {})
    secrets = optional(map(object({
      value  = optional(string)
      source = optional(string)
    })), {})
    variables = optional(map(object({
      value = optional(string)
    })), {})
  }))
  default = {}
}

# Values are normalised to lists of strings by the root module (yaml-config.tf), which also attaches the
# type and allowed values of the property definition. value_type is null for a property that is not
# defined; values is null for a value that is not a scalar or a list. Both are reported by preconditions.
variable "custom_property_values" {
  description = "Custom property values to assign to the repository, keyed by property name"
  type = map(object({
    value_type     = optional(string)
    allowed_values = optional(list(string), [])
    values         = optional(list(string))
  }))
  default = {}
}

variable "branch_protections" {
  description = "Map of branch protection rules to apply"
  type = map(object({
    pattern                         = string
    enforce_admins                  = optional(bool, false)
    allows_deletions                = optional(bool, false)
    allows_force_pushes             = optional(bool, false)
    lock_branch                     = optional(bool, false)
    require_conversation_resolution = optional(bool, false)
    require_signed_commits          = optional(bool, false)
    required_linear_history         = optional(bool, false)

    required_pull_request_reviews = optional(object({
      required_approving_review_count = optional(number, 1)
      dismiss_stale_reviews           = optional(bool, false)
      require_code_owner_reviews      = optional(bool, false)
      require_last_push_approval      = optional(bool, false)
      restrict_dismissals             = optional(bool, false)
      # Actor strings must use the provider's format:
      #   users: "/username"
      #   teams: "orgname/teamslug"
      #   apps:  node ID (use data.github_app.example.node_id)
      dismissal_restrictions = optional(object({
        users = optional(list(string), [])
        teams = optional(list(string), [])
        apps  = optional(list(string), [])
      }))
      pull_request_bypassers = optional(object({
        users = optional(list(string), [])
        teams = optional(list(string), [])
        apps  = optional(list(string), [])
      }))
    }))

    required_status_checks = optional(object({
      strict   = optional(bool, false)
      contexts = optional(list(string), [])
    }))

    restrict_pushes = optional(object({
      # Defaults to false — matching GitHub's default behavior.
      # Set to true to also prevent branch creation by non-allowed actors.
      blocks_creations = optional(bool, false)
      # Actor strings must use the provider's format:
      #   users: "/username"
      #   teams: "orgname/teamslug"
      #   apps:  node ID (use data.github_app.example.node_id)
      push_allowances = optional(object({
        users = optional(list(string), [])
        teams = optional(list(string), [])
        apps  = optional(list(string), [])
      }))
    }))
  }))
  default = {}
}
