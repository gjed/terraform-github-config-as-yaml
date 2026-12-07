# E2E Test Fixture

A self-contained Terraform root module that provisions a complete GitHub organization
using every feature of `terraform-github-config-as-yaml`, then verifies the result
via the GitHub API.

---

## Prerequisites

### 1. Dedicated test organization

This repository uses [`gjed-io`](https://github.com/gjed-io) as its test organization. If you
have forked this repo, create your own **throwaway** organization and update both
`terraform.tfvars` and `config/config.yml` (see Step 1 below).

Do **not** point this fixture at a real org — it creates, modifies, and deletes repositories
and teams, and nothing it touches should be anything you would miss.

Free-tier orgs work out of the box, with two features skipped by design:

- Org rulesets require Team or Enterprise — reported in `skipped_org_rulesets`
- Branch protections on **private** repos require a paid plan — reported in
  `skipped_branch_protections`

The verification script asserts both skips on free tier, so a free org is a valid run. To
exercise those features for real, upgrade the org to Team and set `subscription: team` in
`config/config.yml`.

### 2. GitHub token

Create a **fine-grained** personal access token scoped to the test organization only. Classic
tokens also work, but they grant access to every org you belong to — avoid them here, since
this token can delete repositories.

Organization permissions:

- **Administration** — read and write (org settings, rulesets, Actions permissions)
- **Custom properties** — admin (organization custom property definitions)
- **Dependabot secrets** — read and write (org Dependabot secrets)
- **Members** — read and write (teams, membership)
- **Secrets** — read and write (org Actions secrets)
- **Variables** — read and write (org Actions variables)
- **Webhooks** — read and write (org webhooks)

Repository permissions:

- **Administration** — read and write (repo creation, deletion, branch protection)
- **Contents** — read and write
- **Webhooks** — read and write
- **Custom properties** — read and write (repository property values)
- **Dependabot alerts** — read (verification only)
- **Dependabot secrets** — read and write (repo Dependabot secrets)
- **Environments** — read and write (repo environments, deployment policies, environment secrets and variables)
- **Secrets** — read and write (repo Actions secrets)
- **Variables** — read and write (repo Actions variables)

Set the token in your environment:

```bash
export GITHUB_TOKEN=github_pat_your_token_here
```

### 3. Verified billing contact and `E2E_BILLING_EMAIL`

Since 2026-12-04 GitHub rejects an organization `billing_email` that is not a verified billing contact
(`422 Verify an email and set it as primary from the contacts list.`), so the fixture cannot use a made-up
address. This repository is public, so no address is committed either: `config/config.yml` holds a
placeholder and the run takes the real value from `E2E_BILLING_EMAIL`.

1. Pick an address that matches a verified email of one of the test organization's owners (GitHub verifies
   those immediately), add it as a billing contact at
   `https://github.com/organizations/<org>/settings/billing/subscriptions`, and make it the primary contact.
2. Locally, export it:

   ```bash
   export E2E_BILLING_EMAIL=you@example.com
   ```

3. In CI, store it as the secret `E2E_BILLING_EMAIL` on the `e2e` environment:

   ```bash
   gh secret set E2E_BILLING_EMAIL --env e2e -R <owner>/<repo>
   ```

It is a secret rather than a variable because `terraform plan` prints `billing_email` and Actions logs of a public
repository are public; Actions masks secrets. `make plan` and `make destroy` render `config.rendered/` from
`config/` with the value (never committed, never printed) and fail fast when it is unset. `config/config.yml`
itself is never modified.

### 4. webhook.site URLs (optional)

The fixture references two webhook.site URLs as placeholders. Webhook delivery failures
do **not** block `terraform apply`. If you want live delivery, replace the URLs in
`config/webhook/test-webhooks.yml` with fresh URLs from <https://webhook.site>.

### 5. PyGithub (for verify step only)

```bash
pip install -r requirements.txt
```

---

## Running the E2E Test

### Step 1 — Configure

The org name must be set in **two places**, and both already point at `gjed-io`:

```bash
cd tests/e2e
cp terraform.tfvars.example terraform.tfvars
# Forked this repo? Edit terraform.tfvars: set github_org to your test org name
# and config/config.yml: set organization: to the same org name
```

Both values must match. `terraform.tfvars` configures the GitHub provider (which
org the API calls target). `config/config.yml` is read by the module to configure
org-scoped resources (settings, Actions permissions, webhooks).

### Step 2 — Initialize

```bash
make init
# or from the repo root:
make e2e-init
```

### Step 3 — Validate (no credentials needed)

```bash
make validate
```

### Step 4 — Plan

```bash
make plan
```

Review the plan output carefully. All resources will be prefixed with `e2e-`.

### Step 5 — Apply

```bash
make apply
```

This creates real GitHub resources in your test org. Expect ~30–60 seconds.

### Step 6 — Verify

```bash
make verify
```

Runs `tests/verify_e2e.py` against the live GitHub API. Exits 0 on success.

### Step 7 — Destroy

```bash
make destroy
```

**Always run this after testing.** Removes all `e2e-*` resources from the org.

The organization settings are the one exception. The provider's delete resets `billing_email` to the literal
`email@example.com`, which GitHub rejects now that billing contacts are verified, so `make destroy` removes
`github_organization_settings` from state first (`forget-org-settings.sh`, a no-op when it is not in state).
The test organization keeps the settings the last apply set. The CI workflow does the same.

---

## Feature Coverage

| Feature | Config location | Test resource |
|---|---|---|
| Public repository | `config/repository/test-repos.yml` | `e2e-oss-public` |
| Private repository | `config/repository/test-repos.yml` | `e2e-internal-private` |
| Visibility override (public→private) | `config/repository/test-repos.yml` | `e2e-private-override` |
| Multi-group inheritance | `config/repository/test-repos.yml` | `e2e-multi-group` |
| Per-repo scalar overrides | `config/repository/test-repos.yml` | `e2e-full-featured` |
| `homepage_url`, `license_template` | `config/repository/test-repos.yml` | `e2e-oss-public` |
| Topics merge across groups | `config/group/test-groups.yml` | all repos |
| Repository subdirectory loading | `config/repository/partitioned/` | `e2e-partitioned-repo` |
| Group: base | `config/group/test-groups.yml` | `base` |
| Group: oss-e2e (public, rulesets, webhook) | `config/group/test-groups.yml` | `oss-e2e` |
| Group: internal-e2e (private, branch prot.) | `config/group/test-groups.yml` | `internal-e2e` |
| Group: restricted-actions-e2e | `config/group/test-groups.yml` | `restricted-actions-e2e` |
| Repo ruleset (branch, deletion+PR) | `config/ruleset/test-rulesets.yml` | `e2e-oss-protection` |
| Repo ruleset (required_signatures) | `config/ruleset/test-rulesets.yml` | `e2e-internal-protection` |
| Repo ruleset (required_status_checks) | `config/ruleset/test-rulesets.yml` | `e2e-require-ci` |
| Repo ruleset (commit_message_pattern, evaluate) | `config/ruleset/test-rulesets.yml` | `e2e-commit-convention` |
| Repo ruleset (tag target, bypass_actors) | `config/ruleset/test-rulesets.yml` | `e2e-tag-protection` |
| Repo ruleset (branch_name_pattern) | `config/ruleset/test-rulesets.yml` | `e2e-branch-naming` |
| Ruleset template + inline override | `config/repository/test-repos.yml` | `e2e-full-featured` |
| Org ruleset (`scope: organization`) | `config/ruleset/test-rulesets.yml` | `e2e-org-protection` |
| `subscription_warnings` output (free tier) | `config/config.yml` | `e2e-internal-private` |
| `skipped_org_rulesets` output (free tier) | `config/ruleset/test-rulesets.yml` | `e2e-org-protection` |
| `skipped_branch_protections` output (free tier) | `config/group/test-groups.yml` | `e2e-internal-private`, `e2e-multi-group` |
| Repo environment (custom branch/tag policies, secret, variable) | `config/repository/test-repos.yml` | `e2e-oss-public` |
| `skipped_environments` output (free tier) | `config/repository/test-repos.yml` | `e2e-internal-private` |
| Custom properties (definitions, group and repo values) | `config/custom-property/test-properties.yml` | `e2e-oss-public` |
| `managed_custom_properties` output (any tier) | `config/custom-property/test-properties.yml` | `e2e-oss-public` |
| Vulnerability alerts enabled | `config/group/test-groups.yml` | all repos |
| Secret scanning and push protection (`security_and_analysis`) | `config/repository/test-repos.yml` | `e2e-oss-public` |
| Branch protection (basic) | `config/branch-protection/test-branch-protections.yml` | `e2e-main-bp` |
| Branch protection (strict, all fields) | `config/branch-protection/test-branch-protections.yml` | `e2e-strict-bp` |
| Team tier 0 (root) | `config/team/test-teams.yml` | `e2e-platform` |
| Team tier 1 (child, round-robin delegation) | `config/team/test-teams.yml` | `e2e-backend` |
| Team tier 2 (grandchild, secret) | `config/team/test-teams.yml` | `e2e-api` |
| Repo webhook (string ref, env secret) | `config/webhook/test-webhooks.yml` | `e2e-webhook` |
| Repo webhook (inline definition) | `config/repository/test-repos.yml` | `e2e-full-featured` |
| Org webhook | `config/webhook/test-webhooks.yml` | `e2e-org-webhook` |
| Repo Actions config (restricted) | `config/group/test-groups.yml` | `e2e-actions-restricted` |
| Org Actions config | `config/config.yml` | org-level |
| Org settings (billing_email from `E2E_BILLING_EMAIL`, company, etc.) | `config/config.yml` | org-level |
| Membership management (disabled by default) | `config/membership/test-members.yml` | — |

---

## Testing Team/Enterprise Features

### Org rulesets (requires Team or Enterprise org)

1. Upgrade your test org to the Team plan
2. Edit `tests/e2e/config/config.yml`: change `subscription: free` to `subscription: team`
3. Re-run `make plan && make apply`

The `e2e-org-protection` ruleset (currently skipped on free tier) will now be applied.
`skipped_org_rulesets` output will be null.

### Security manager teams (requires Team or Enterprise org)

1. Upgrade your test org and set `subscription: team`
2. Uncomment the `security:` block in `tests/e2e/config/config.yml`
3. Re-run `make plan && make apply`

---

## Testing Membership Management

> ⚠️ **High risk.** Read carefully before enabling.

1. Edit `tests/e2e/config/membership/test-members.yml`:

   ```yaml
   your_github_username: member
   ```

2. Edit `terraform.tfvars`:

   ```hcl
   membership_management_enabled = true
   ```

3. Run `make plan` and review the output — confirm only the expected ADD appears. Use `make`
   rather than `terraform` directly: it renders the config with `E2E_BILLING_EMAIL` and removes
   the org settings from state before destroy.

4. Run `make apply`.

5. When done, remove the username from `test-members.yml` and run `make plan && make apply`
   again to clean up before running `make destroy`.

---

## Cleanup

After every test run:

```bash
make destroy
```

The fixture sets `archive_on_destroy = false`, so `make destroy` permanently deletes the
`e2e-*` repos rather than archiving them (the module default of `archive_on_destroy = true`
would archive them, leaving the names taken and colliding with the next apply).

If destroy fails partway through, you can re-run it or manually delete `e2e-*` repos
and teams from the GitHub org UI. The `e2e-` prefix makes them easy to find.
