.PHONY: help init validate render plan plan-show apply verify destroy clean

# plan and destroy read the config copy rendered by render-config.sh, which carries the
# real billing_email. validate and init work on the committed placeholder.
plan destroy: export TF_VAR_config_path := $(abspath config.rendered)

PLAN_FILE := tfplan

help:
	@echo "E2E Test Fixture — GitHub Org Terraform"
	@echo ""
	@echo "Prerequisites:"
	@echo "  E2E_BILLING_EMAIL must be set to a verified billing contact of the test org"
	@echo "    (plan and destroy fail fast without it). See README.md."
	@echo "  GITHUB_TOKEN must be set (fine-grained PAT scoped to the test org —"
	@echo "    org: Administration/Members/Webhooks write; repo: Administration/"
	@echo "    Contents/Webhooks write, Dependabot alerts read). See README.md."
	@echo "  terraform.tfvars must exist (copy from terraform.tfvars.example)"
	@echo "  PyGithub must be installed: pip install -r requirements.txt"
	@echo ""
	@echo "Usage: make [target]"
	@echo ""
	@echo "Targets:"
	@echo "  init       Download providers and modules"
	@echo "  validate   Validate Terraform configuration (no credentials needed)"
	@echo "  render     Render config.rendered/ with E2E_BILLING_EMAIL (plan and destroy run it)"
	@echo "  plan       Preview changes"
	@echo "  plan-show  Show saved plan in human-readable format"
	@echo "  apply      Apply changes (creates real GitHub resources)"
	@echo "  verify     Run post-apply assertions via GitHub API"
	@echo "  destroy    Destroy all e2e-* resources (run after testing)"
	@echo "  clean      Remove Terraform cache and plan file"
	@echo ""
	@echo "Typical workflow:"
	@echo "  make init"
	@echo "  make plan"
	@echo "  make apply"
	@echo "  make verify"
	@echo "  make destroy"

init:
	@echo "Initializing Terraform..."
	terraform init

validate:
	@echo "Validating Terraform configuration..."
	terraform validate

render:
	./render-config.sh

plan: render
	@echo "Planning Terraform changes..."
	terraform plan -out=$(PLAN_FILE)
	@echo ""
	@echo "Plan saved to $(PLAN_FILE). Run 'make apply' to apply."

plan-show:
	@if [ ! -f "$(PLAN_FILE)" ]; then \
		echo "Error: No plan file found. Run 'make plan' first."; \
		exit 1; \
	fi
	terraform show $(PLAN_FILE)

apply:
	@if [ ! -f "$(PLAN_FILE)" ]; then \
		echo "Error: No plan file found. Run 'make plan' first."; \
		exit 1; \
	fi
	@echo "Applying Terraform changes..."
	terraform apply $(PLAN_FILE)
	@rm -f $(PLAN_FILE)

verify:
	@echo "Running post-apply verification..."
	@echo "Exporting outputs to /tmp/e2e_outputs.json..."
	terraform output -json > /tmp/e2e_outputs.json
	python3 ../verify_e2e.py /tmp/e2e_outputs.json
	@rm -f /tmp/e2e_outputs.json

# The org settings are dropped from state first: the provider's delete resets
# billing_email to a literal address GitHub now rejects. See forget-org-settings.sh.
destroy: render
	@echo "WARNING: This will destroy all e2e-* resources in your test org!"
	@echo "The organization settings stay as the last apply left them."
	@echo "Press Ctrl-C within 5 seconds to abort..."
	@sleep 5
	./forget-org-settings.sh
	terraform destroy

clean:
	@echo "Cleaning Terraform cache..."
	rm -rf .terraform
	rm -f .terraform.lock.hcl
	rm -f $(PLAN_FILE)
	rm -rf config.rendered
	@echo "Note: State files are preserved for safety."
