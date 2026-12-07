variable "github_org" {
  description = "GitHub organization name to provision e2e test resources into. Use a dedicated throwaway test org."
  type        = string
}

variable "config_path" {
  description = "Directory the module reads its YAML config from. Empty uses the committed config/, whose billing_email is a placeholder; plan and apply need the copy rendered by render-config.sh."
  type        = string
  default     = ""
}

variable "webhook_secret" {
  description = "Secret value for the e2e-webhook. Can be any string; webhook.site ignores secrets."
  type        = string
  sensitive   = true
  default     = "e2e-test-secret"
}

variable "e2e_secret_value" {
  description = "Value for the env:E2E_SECRET_VALUE secret references in tests/e2e/config (org, group, and repo secrets). Any string works."
  type        = string
  sensitive   = true
  default     = "e2e-test-secret"
}

variable "membership_management_enabled" {
  description = <<-EOT
    Enable organization membership management for e2e testing.
    Defaults to false for safety. To test membership features, set to true and
    add a real GitHub username to config/membership/test-members.yml.
  EOT
  type        = bool
  default     = false
}
