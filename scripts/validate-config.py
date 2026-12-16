#!/usr/bin/env python3
"""
Validate YAML configuration files for GitHub organization management.

Usage:
    python scripts/validate-config.py
    python scripts/validate-config.py --strict
    python scripts/validate-config.py --config-dir=tests/e2e/config
"""

from __future__ import annotations

import re
import sys
import yaml
from pathlib import Path

DEFAULT_CONFIG_DIR = Path(__file__).parent.parent / "config"

CONFIG_DIR = DEFAULT_CONFIG_DIR

# New directory structure paths
GROUP_DIR = CONFIG_DIR / "group"
REPOSITORY_DIR = CONFIG_DIR / "repository"
RULESET_DIR = CONFIG_DIR / "ruleset"
TEAM_DIR = CONFIG_DIR / "team"
MEMBERSHIP_DIR = CONFIG_DIR / "membership"
WEBHOOK_DIR = CONFIG_DIR / "webhook"
BRANCH_PROTECTION_DIR = CONFIG_DIR / "branch-protection"
SECRET_DIR = CONFIG_DIR / "secret"
CUSTOM_PROPERTY_DIR = CONFIG_DIR / "custom-property"


def set_config_dir(config_dir: Path) -> None:
    """Point every directory constant at `config_dir`.

    The constants are read throughout main(), so rebinding them here is what
    makes --config-dir take effect. Without it the script always validated the
    repository's own config/ regardless of the path it was given.
    """
    global CONFIG_DIR, GROUP_DIR, REPOSITORY_DIR, RULESET_DIR
    global TEAM_DIR, MEMBERSHIP_DIR, WEBHOOK_DIR, BRANCH_PROTECTION_DIR, SECRET_DIR
    global CUSTOM_PROPERTY_DIR

    CONFIG_DIR = config_dir
    GROUP_DIR = CONFIG_DIR / "group"
    REPOSITORY_DIR = CONFIG_DIR / "repository"
    RULESET_DIR = CONFIG_DIR / "ruleset"
    TEAM_DIR = CONFIG_DIR / "team"
    MEMBERSHIP_DIR = CONFIG_DIR / "membership"
    WEBHOOK_DIR = CONFIG_DIR / "webhook"
    BRANCH_PROTECTION_DIR = CONFIG_DIR / "branch-protection"
    SECRET_DIR = CONFIG_DIR / "secret"
    CUSTOM_PROPERTY_DIR = CONFIG_DIR / "custom-property"

VALID_VISIBILITIES = ["public", "private", "internal"]
VALID_MEMBERSHIP_ROLES = ["member", "admin"]
VALID_PERMISSIONS = ["pull", "triage", "push", "maintain", "admin"]
VALID_SUBSCRIPTIONS = ["free", "pro", "team", "enterprise"]

# Settings keys that require GitHub Enterprise subscription (internal repositories only exist
# there). The secret scanning keys are not tier-gated; see ORG_SECRET_SCANNING_SETTINGS.
ENTERPRISE_ONLY_SETTINGS = [
    "members_can_create_internal_repositories",
]

# Org settings for secret scanning. They pass through on every tier, because secret scanning is
# free on public repositories and the paid license is not tied to Enterprise.
# advanced_security_enabled_for_new_repositories needs a GHAS license, which the module cannot see.
ORG_SECRET_SCANNING_SETTINGS = [
    "advanced_security_enabled_for_new_repositories",
    "secret_scanning_enabled_for_new_repositories",
    "secret_scanning_push_protection_enabled_for_new_repositories",
]

# All valid settings keys (used for schema validation).
# Note: two_factor_requirement is intentionally excluded — the GitHub Terraform provider
# (~> 6.0) does not expose it as a resource attribute. Use the GitHub org security UI instead.
VALID_SETTINGS_KEYS = [
    "billing_email",
    "company",
    "blog",
    "email",
    "location",
    "description",
    "default_repository_permission",
    "members_can_create_repositories",
    "members_can_create_public_repositories",
    "members_can_create_private_repositories",
    "members_can_fork_private_repositories",
    "web_commit_signoff_required",
    "dependabot_alerts_enabled_for_new_repositories",
    "dependabot_security_updates_enabled_for_new_repositories",
    "dependency_graph_enabled_for_new_repositories",
] + ORG_SECRET_SCANNING_SETTINGS + ENTERPRISE_ONLY_SETTINGS

VALID_DEFAULT_REPOSITORY_PERMISSIONS = ["none", "read", "write", "admin"]

VALID_RULE_TYPES = [
    "deletion",
    "non_fast_forward",
    "required_linear_history",
    "required_signatures",
    "pull_request",
    "required_status_checks",
    "creation",
    "update",
    "required_deployments",
    "branch_name_pattern",
    "commit_message_pattern",
    "commit_author_email_pattern",
    "committer_email_pattern",
]
VALID_SCOPES = ["organization", "repository"]
VALID_MERGE_METHODS = ["merge", "squash", "rebase"]

# Keys that yaml-config.tf reads from group entries. Anything else is silently
# dropped by Terraform, so unknown keys are reported as warnings.
VALID_GROUP_KEYS = {
    "visibility",
    "homepage_url",
    "has_wiki",
    "has_issues",
    "has_projects",
    "has_discussions",
    "allow_merge_commit",
    "allow_squash_merge",
    "allow_rebase_merge",
    "allow_auto_merge",
    "allow_update_branch",
    "delete_branch_on_merge",
    "web_commit_signoff_required",
    "vulnerability_alerts",
    "secret_scanning",
    "secret_scanning_push_protection",
    "license_template",
    "topics",
    "teams",
    "collaborators",
    "rulesets",
    "branch_protections",
    "webhooks",
    "actions",
    "secrets",
    "variables",
    "environments",
    "custom_property_values",
}
# Repository entries accept every group key plus the two identity fields.
VALID_REPOSITORY_KEYS = VALID_GROUP_KEYS | {"description", "groups"}

# Repository secret scanning booleans (github_repository security_and_analysis)
SECRET_SCANNING_KEYS = ("secret_scanning", "secret_scanning_push_protection")

# Known-dead keys that consumers copy from old shipped configs; map to a targeted hint.
DEAD_KEY_HINTS = {
    "require_linear_history": (
        "not a repository setting. Use a 'required_linear_history' rule in a ruleset "
        "or branch protection instead"
    ),
}

# Org-level secret/variable maps accepted in each config/secret/*.yml file
VALID_ORG_SECRET_TYPES = ["actions_secrets", "actions_variables", "dependabot_secrets"]
VALID_SECRET_VISIBILITIES = ["all", "private", "selected"]
# Names are upper-cased by GitHub, so lowercase names would cause a perpetual diff.
SECRET_NAME_RE = re.compile(r"[A-Z_][A-Z0-9_]*")
# Secret values are references resolved from the secret_values Terraform variable.
SECRET_REF_RE = re.compile(r"env:[A-Za-z0-9_]+")

# Keys accepted inside one `environments:` entry, and its nested blocks.
VALID_ENVIRONMENT_KEYS = {
    "wait_timer",
    "can_admins_bypass",
    "prevent_self_review",
    "reviewers",
    "deployment_branch_policy",
    "secrets",
    "variables",
}
VALID_ENVIRONMENT_REVIEWER_KEYS = {"users", "teams"}
VALID_DEPLOYMENT_BRANCH_POLICY_KEYS = {
    "protected_branches",
    "custom_branch_policies",
    "branch_patterns",
    "tag_patterns",
}
# GitHub accepts wait timers of 0-43200 minutes and at most 6 reviewers per environment.
MAX_ENVIRONMENT_WAIT_TIMER = 43200
MAX_ENVIRONMENT_REVIEWERS = 6

# Custom property definitions (config/custom-property/*.yml).
VALID_CUSTOM_PROPERTY_TYPES = ["string", "single_select", "multi_select", "true_false"]
SELECT_CUSTOM_PROPERTY_TYPES = ["single_select", "multi_select"]
VALID_CUSTOM_PROPERTY_EDITORS = ["org_actors", "org_and_repo_actors"]
VALID_CUSTOM_PROPERTY_KEYS = {
    "description",
    "value_type",
    "required",
    "default_value",
    "allowed_values",
    "values_editable_by",
}

VALID_TEAM_PRIVACIES = ["closed", "secret"]
# The GitHub provider only accepts these two values and rejects any other
# casing. Compared case-insensitively so existing lowercase configurations,
# which the module normalises, are not reported as errors.
VALID_DELEGATION_ALGORITHMS = ["ROUND_ROBIN", "LOAD_BALANCE"]


def load_yaml(filepath: Path) -> dict:
    """Load and parse a YAML file."""
    try:
        with open(filepath) as f:
            return yaml.safe_load(f) or {}
    except yaml.YAMLError as e:
        raise ValueError(f"Invalid YAML in {filepath}: {e}")


def load_yaml_directory(directory: Path) -> dict:
    """Load and merge all YAML files from a directory."""
    if not directory.exists():
        return {}

    merged = {}
    for filepath in sorted(directory.glob("*.yml")):
        content = load_yaml(filepath)
        if content:
            merged.update(content)
    return merged


def load_repository_config(directory: Path) -> dict:
    """Load repository definitions, including one-level subdirectories.

    Mirrors the file collection in yaml-config.tf: top-level *.yml files
    plus *.yml files from each immediate subdirectory. Subdirectories are
    purely organizational and are always loaded.
    """
    if not directory.exists():
        return {}

    merged = load_yaml_directory(directory)

    for subdir in sorted(d.name for d in directory.iterdir() if d.is_dir()):
        merged.update(load_yaml_directory(directory / subdir))

    return merged


def split_rulesets_by_scope(rulesets: dict) -> tuple[dict, dict]:
    """Split rulesets into repo-scoped and org-scoped maps.

    Returns (repo_rulesets, org_rulesets).
    Definitions without 'scope' or with 'scope: repository' are repo-scoped.
    Definitions with 'scope: organization' are org-scoped.
    """
    repo_rulesets = {}
    org_rulesets = {}
    for name, config in rulesets.items():
        if isinstance(config, dict) and config.get("scope") == "organization":
            org_rulesets[name] = config
        else:
            repo_rulesets[name] = config
    return repo_rulesets, org_rulesets


def validate_config(config: dict, webhooks: dict) -> tuple[list[str], list[str]]:
    """Validate config.yml. Returns (errors, warnings)."""
    errors = []
    warnings = []

    if "organization" not in config:
        errors.append("config.yml: Missing required field 'organization'")

    subscription = config.get("subscription", "free")
    if subscription not in VALID_SUBSCRIPTIONS:
        errors.append(f"config.yml: Invalid subscription '{subscription}'")

    # Validate org_webhooks references
    is_organization = config.get("is_organization", True)
    org_webhooks = config.get("org_webhooks", [])
    if org_webhooks:
        if not isinstance(org_webhooks, list) or not all(
            isinstance(n, str) for n in org_webhooks
        ):
            errors.append(
                "config.yml: 'org_webhooks' must be a list of webhook name strings, "
                f"got {type(org_webhooks).__name__}"
            )
        else:
            if not is_organization:
                warnings.append(
                    "config.yml: 'org_webhooks' is set but 'is_organization' is false — "
                    "org webhooks will not be created for personal accounts"
                )
            for name in org_webhooks:
                if name not in webhooks:
                    errors.append(
                        f"config.yml: org_webhooks references '{name}' which is not defined in config/webhook/"
                    )
                elif not webhooks[name].get("events"):
                    errors.append(
                        f"config/webhook/{name}: 'events' must define at least one event "
                        "(required by the GitHub provider)"
                    )

    # Validate optional security section
    security = config.get("security")
    if security is not None:
        if not isinstance(security, dict):
            errors.append("config.yml: 'security' must be a mapping")
        else:
            # Warn on unknown keys — the section is narrow enough to make typos detectable cheaply
            known_security_keys = {"security_manager_teams"}
            unknown_keys = set(security.keys()) - known_security_keys
            if unknown_keys:
                warnings.append(
                    f"config.yml: Unknown key(s) in 'security': {', '.join(sorted(unknown_keys))}"
                )

            # Use key presence check rather than .get() to distinguish an absent key
            # from one explicitly set to null — the latter is invalid for Terraform (toset(null) errors).
            if "security_manager_teams" in security:
                teams = security["security_manager_teams"]
                if teams is None:
                    errors.append(
                        "config.yml: 'security.security_manager_teams' must be a list, not null "
                        "(use [] for an empty list)"
                    )
                elif not isinstance(teams, list):
                    errors.append(
                        "config.yml: 'security.security_manager_teams' must be a list"
                    )
                else:
                    for i, team in enumerate(teams):
                        if not isinstance(team, str):
                            errors.append(
                                f"config.yml: 'security.security_manager_teams[{i}]' must be a string, got {type(team).__name__}"
                            )
                    # Tier warning is informational — emit regardless of other unrelated errors
                    # so users always see it on re-run after fixing separate issues.
                    if len(teams) > 0 and subscription in ["free", "pro"]:
                        warnings.append(
                            f"config.yml: security_manager_teams configured but subscription '{subscription}' "
                            "does not support security manager roles (requires 'team' or 'enterprise') — "
                            "resources will be skipped"
                        )

    return errors, warnings


def validate_settings(config: dict) -> tuple[list[str], list[str]]:
    """5.1-5.3 Validate optional settings: block in config.yml.

    Returns (errors, warnings).
    """
    errors: list[str] = []
    warnings: list[str] = []

    settings = config.get("settings")
    if settings is None:
        return errors, warnings

    if not isinstance(settings, dict):
        errors.append("config.yml: 'settings' must be a mapping")
        return errors, warnings

    subscription = config.get("subscription", "free")
    is_organization = config.get("is_organization", True)

    # Warn when settings: is present but is_organization: false — Terraform will silently ignore it
    if not is_organization:
        warnings.append(
            "config.yml: 'settings' block is present but 'is_organization' is false — "
            "organization settings will not be applied (Terraform ignores them for personal accounts)"
        )

    # 5.1 Check for unknown keys
    for key in settings:
        if key not in VALID_SETTINGS_KEYS:
            # Give a specific, actionable message for two_factor_requirement
            if key == "two_factor_requirement":
                errors.append(
                    "config.yml: settings.two_factor_requirement is not managed by Terraform "
                    "(the integrations/github provider ~> 6.0 does not expose this attribute). "
                    "Configure two-factor requirement via the GitHub organization security settings UI. "
                    "See docs/CONFIGURATION.md for details."
                )
            else:
                errors.append(f"config.yml: settings: unknown key '{key}'")

    # billing_email is required by the provider when the settings block is active
    billing_email = settings.get("billing_email")
    if not isinstance(billing_email, str) or not billing_email.strip():
        errors.append(
            "config.yml: settings.billing_email is required when 'settings' is present"
        )

    # Validate default_repository_permission value
    perm = settings.get("default_repository_permission")
    if perm is not None and perm not in VALID_DEFAULT_REPOSITORY_PERMISSIONS:
        errors.append(
            f"config.yml: settings.default_repository_permission: "
            f"invalid value '{perm}' (must be one of: "
            f"{', '.join(VALID_DEFAULT_REPOSITORY_PERMISSIONS)})"
        )

    # 5.2 Warn when enterprise-only settings are present on non-enterprise tiers
    if subscription != "enterprise":
        skipped = [k for k in ENTERPRISE_ONLY_SETTINGS if k in settings]
        if skipped:
            warnings.append(
                f"config.yml: settings: enterprise-only settings will be "
                f"skipped on '{subscription}' tier: {', '.join(skipped)}"
            )

        # advanced_security is passed through on every tier, but enabling it fails to apply on
        # an organization without a GitHub Advanced Security license.
        if settings.get("advanced_security_enabled_for_new_repositories") is True:
            warnings.append(
                f"config.yml: settings.advanced_security_enabled_for_new_repositories is true on "
                f"the '{subscription}' tier: the apply fails unless the organization has a "
                f"GitHub Advanced Security license"
            )

    return errors, warnings


def validate_unknown_keys(
    entries: dict, valid_keys: set[str], kind: str, label: str
) -> list[str]:
    """Warn on keys in group/repository entries that the module never reads."""
    warnings = []
    for name, entry in entries.items():
        if not isinstance(entry, dict):
            continue
        # key=str: YAML keys may be ints/bools, which cannot be sorted against strings
        for key in sorted(set(entry) - valid_keys, key=str):
            hint = DEAD_KEY_HINTS.get(
                key, "unknown key, ignored by the module (typo or obsolete?)"
            )
            warnings.append(f"{label}: {kind} '{name}' key '{key}': {hint}")
    return warnings


def validate_groups(groups: dict, org_ruleset_names: set) -> list[str]:
    """Validate groups configuration."""
    errors = []

    for group_name, group_config in groups.items():
        if not isinstance(group_config, dict):
            errors.append(f"groups: Group '{group_name}' must be a dictionary")
            continue

        # Validate visibility if specified
        visibility = group_config.get("visibility")
        if visibility and visibility not in VALID_VISIBILITIES:
            errors.append(
                f"groups: Group '{group_name}' has invalid visibility '{visibility}'"
            )

        # Validate teams if specified
        teams = group_config.get("teams", {})
        if teams:
            for team, permission in teams.items():
                if permission not in VALID_PERMISSIONS:
                    errors.append(
                        f"groups: Group '{group_name}' team '{team}' has invalid permission '{permission}'"
                    )

        # Org rulesets must not be assigned to groups via rulesets:
        for ruleset_entry in group_config.get("rulesets", []):
            if isinstance(ruleset_entry, str):
                entry_name = ruleset_entry
            elif isinstance(ruleset_entry, dict):
                entry_name = ruleset_entry.get("template", "")
            else:
                errors.append(
                    f"groups: Group '{group_name}' has invalid ruleset entry "
                    f"'{ruleset_entry}' (must be a string or dictionary)"
                )
                continue
            if entry_name in org_ruleset_names:
                errors.append(
                    f"groups: Group '{group_name}' references org-scoped ruleset '{entry_name}' "
                    f"via 'rulesets:' — org rulesets apply globally and cannot be assigned per-group"
                )
            if isinstance(ruleset_entry, dict):
                errors.extend(
                    validate_override_rules(
                        f"{entry_name} (override in group '{group_name}')",
                        ruleset_entry,
                    )
                )

    return errors


def validate_repositories(
    repos: dict, groups: dict, repo_rulesets: dict, org_ruleset_names: set
) -> list[str]:
    """Validate repositories configuration."""
    errors = []

    for repo_name, repo_config in repos.items():
        if not isinstance(repo_config, dict):
            errors.append(
                f"repositories: Repository '{repo_name}' must be a dictionary"
            )
            continue

        # Check required fields
        if "description" not in repo_config:
            errors.append(
                f"repositories: Repository '{repo_name}' missing 'description'"
            )

        if "groups" not in repo_config:
            errors.append(f"repositories: Repository '{repo_name}' missing 'groups'")
        else:
            # Validate group references
            for group in repo_config["groups"]:
                if group not in groups:
                    errors.append(
                        f"repositories: Repository '{repo_name}' references unknown group '{group}'"
                    )

        # Validate visibility if specified
        visibility = repo_config.get("visibility")
        if visibility and visibility not in VALID_VISIBILITIES:
            errors.append(
                f"repositories: Repository '{repo_name}' has invalid visibility '{visibility}'"
            )

        # Validate teams if specified
        teams = repo_config.get("teams", {})
        for team, permission in teams.items():
            if permission not in VALID_PERMISSIONS:
                errors.append(
                    f"repositories: Repository '{repo_name}' team '{team}' has invalid permission '{permission}'"
                )

        # Validate ruleset references
        for ruleset_entry in repo_config.get("rulesets", []):
            # Handle both string references and template references
            if isinstance(ruleset_entry, str):
                if ruleset_entry in org_ruleset_names:
                    errors.append(
                        f"repositories: Repository '{repo_name}' references org-scoped ruleset '{ruleset_entry}' "
                        f"via 'rulesets:' — org rulesets apply globally and cannot be assigned per-repository"
                    )
                elif ruleset_entry not in repo_rulesets:
                    errors.append(
                        f"repositories: Repository '{repo_name}' references unknown ruleset '{ruleset_entry}'"
                    )
            elif isinstance(ruleset_entry, dict) and "template" in ruleset_entry:
                template_name = ruleset_entry["template"]
                if template_name in org_ruleset_names:
                    errors.append(
                        f"repositories: Repository '{repo_name}' references org-scoped ruleset '{template_name}' "
                        f"via 'rulesets:' — org rulesets apply globally and cannot be assigned per-repository"
                    )
                elif template_name not in repo_rulesets:
                    errors.append(
                        f"repositories: Repository '{repo_name}' references unknown template '{template_name}'"
                    )
                errors.extend(
                    validate_override_rules(
                        f"{template_name} (override in repository '{repo_name}')",
                        ruleset_entry,
                    )
                )

    return errors


def validate_rule_pull_request(label: str, rule) -> list[str]:
    """Validate required_reviewers and allowed_merge_methods of a pull_request rule."""
    if not isinstance(rule, dict) or rule.get("type") != "pull_request":
        return []
    parameters = rule.get("parameters")
    if not isinstance(parameters, dict):
        return []
    return validate_required_reviewers(
        label, parameters.get("required_reviewers")
    ) + validate_allowed_merge_methods(label, parameters.get("allowed_merge_methods"))


def validate_override_rules(label: str, ruleset_entry: dict) -> list[str]:
    """Validate the pull_request rules in the inline `rules` override of a template entry.

    Group and repository `rulesets:` entries of the form `{template: x, rules: [...]}`
    replace the template's rules, so they bypass validate_rulesets.
    """
    rules = ruleset_entry.get("rules")
    if not isinstance(rules, list):
        return []
    errors = []
    for rule in rules:
        errors.extend(validate_rule_pull_request(label, rule))
    return errors


def validate_allowed_merge_methods(ruleset_name: str, allowed_merge_methods) -> list[str]:
    """Validate the allowed_merge_methods parameter of a pull_request rule."""
    if allowed_merge_methods is None:
        return []

    prefix = f"rulesets: Ruleset '{ruleset_name}' field 'allowed_merge_methods'"
    if not isinstance(allowed_merge_methods, list):
        return [
            f"{prefix} must be a list, got {type(allowed_merge_methods).__name__!r}"
        ]
    if not allowed_merge_methods:
        return [
            f"{prefix} must not be empty, got []; omit it to keep GitHub's default "
            f"or list at least one of {', '.join(VALID_MERGE_METHODS)}"
        ]

    errors = []
    seen = set()
    for method in allowed_merge_methods:
        if not isinstance(method, str):
            errors.append(f"{prefix} entries must be strings, got {method!r}")
        elif method not in VALID_MERGE_METHODS:
            errors.append(
                f"{prefix} has invalid value {method!r} "
                f"(valid: {', '.join(VALID_MERGE_METHODS)})"
            )
        elif method in seen:
            errors.append(f"{prefix} lists {method!r} more than once")
        else:
            seen.add(method)
    return errors


def validate_required_reviewers(ruleset_name: str, required_reviewers) -> list[str]:
    """Validate the required_reviewers parameter of a pull_request rule."""
    if required_reviewers is None:
        return []

    def error(field: str, message: str) -> str:
        return f"rulesets: Ruleset '{ruleset_name}' field '{field}' {message}"

    if not isinstance(required_reviewers, list):
        return [
            error(
                "required_reviewers",
                f"must be a list, got {type(required_reviewers).__name__!r}",
            )
        ]
    if len(required_reviewers) > 15:
        return [
            error(
                "required_reviewers",
                f"must have at most 15 entries, got {len(required_reviewers)}",
            )
        ]

    errors = []
    for i, entry in enumerate(required_reviewers):
        field = f"required_reviewers[{i}]"
        if not isinstance(entry, dict):
            errors.append(error(field, "must be a mapping"))
            continue

        reviewer = entry.get("reviewer")
        if not isinstance(reviewer, dict):
            errors.append(error(f"{field}.reviewer", "must be a mapping"))
        else:
            slug = reviewer.get("slug")
            reviewer_id = reviewer.get("id")
            if (slug is None) == (reviewer_id is None):
                errors.append(
                    error(f"{field}.reviewer", "must set exactly one of 'slug' or 'id'")
                )
            if slug is not None and not (
                isinstance(slug, str) and _SLUG_RE.match(slug)
            ):
                errors.append(
                    error(
                        f"{field}.reviewer.slug",
                        f"must be a valid team slug, got {slug!r}",
                    )
                )
            if reviewer_id is not None and (
                not isinstance(reviewer_id, int)
                or isinstance(reviewer_id, bool)
                or reviewer_id <= 0
            ):
                errors.append(
                    error(
                        f"{field}.reviewer.id",
                        f"must be a positive integer, got {reviewer_id!r}",
                    )
                )
            if "type" in reviewer and reviewer["type"] != "Team":
                errors.append(
                    error(
                        f"{field}.reviewer.type",
                        f"must be 'Team', got {reviewer['type']!r}",
                    )
                )

        file_patterns = entry.get("file_patterns")
        if (
            not isinstance(file_patterns, list)
            or not file_patterns
            or not all(isinstance(p, str) and p for p in file_patterns)
        ):
            errors.append(
                error(
                    f"{field}.file_patterns",
                    "must be a non-empty list of non-empty strings",
                )
            )

        minimum_approvals = entry.get("minimum_approvals")
        if (
            not isinstance(minimum_approvals, int)
            or isinstance(minimum_approvals, bool)
            or not 0 <= minimum_approvals <= 10
        ):
            errors.append(
                error(
                    f"{field}.minimum_approvals",
                    f"must be an integer between 0 and 10, got {minimum_approvals!r}",
                )
            )

    return errors



def validate_rulesets(rulesets: dict) -> list[str]:
    """Validate rulesets configuration."""
    errors = []

    for ruleset_name, ruleset_config in rulesets.items():
        if not isinstance(ruleset_config, dict):
            errors.append(f"rulesets: Ruleset '{ruleset_name}' must be a dictionary")
            continue

        # Validate scope if specified
        scope = ruleset_config.get("scope")
        if scope is not None and scope not in VALID_SCOPES:
            errors.append(
                f"rulesets: Ruleset '{ruleset_name}' has invalid scope '{scope}' "
                f"(valid: {', '.join(VALID_SCOPES)})"
            )

        # Check required fields
        if "target" not in ruleset_config:
            errors.append(f"rulesets: Ruleset '{ruleset_name}' missing 'target'")
        elif ruleset_config["target"] not in ["branch", "tag"]:
            errors.append(
                f"rulesets: Ruleset '{ruleset_name}' has invalid target '{ruleset_config['target']}'"
            )

        if "enforcement" not in ruleset_config:
            errors.append(f"rulesets: Ruleset '{ruleset_name}' missing 'enforcement'")
        elif ruleset_config["enforcement"] not in ["active", "evaluate", "disabled"]:
            errors.append(
                f"rulesets: Ruleset '{ruleset_name}' has invalid enforcement '{ruleset_config['enforcement']}'"
            )

        if "conditions" not in ruleset_config:
            errors.append(f"rulesets: Ruleset '{ruleset_name}' missing 'conditions'")

        if "rules" not in ruleset_config:
            errors.append(f"rulesets: Ruleset '{ruleset_name}' missing 'rules'")
        else:
            is_org_scoped = ruleset_config.get("scope") == "organization"
            for rule in ruleset_config["rules"]:
                if "type" not in rule:
                    errors.append(
                        f"rulesets: Ruleset '{ruleset_name}' has rule without 'type'"
                    )
                elif rule["type"] not in VALID_RULE_TYPES:
                    errors.append(
                        f"rulesets: Ruleset '{ruleset_name}' has invalid rule type '{rule['type']}'"
                    )
                elif is_org_scoped and rule["type"] == "required_deployments":
                    errors.append(
                        f"rulesets: Org-scoped ruleset '{ruleset_name}' uses rule type "
                        f"'required_deployments' which is not supported for organization rulesets"
                    )
                else:
                    errors.extend(validate_rule_pull_request(ruleset_name, rule))

    return errors


_SLUG_RE = re.compile(r"^[a-z0-9]([a-z0-9\-]*[a-z0-9])?$")


def load_team_directory(directory: Path) -> dict:
    """Load team configs with per-file duplicate slug detection.

    Unlike load_yaml_directory (which silently overwrites duplicates), this
    raises ValueError when the same top-level slug appears in more than one file.
    """
    teams: dict = {}
    sources: dict = {}
    for team_file in sorted(directory.glob("*.yml")):
        file_teams = load_yaml(team_file)
        if not file_teams:
            continue
        if not isinstance(file_teams, dict):
            raise ValueError(
                f"Team configuration file must contain a mapping: {team_file.name}"
            )
        for slug, team_config in file_teams.items():
            if slug in teams:
                raise ValueError(
                    f"Duplicate top-level team slug '{slug}' found in "
                    f"'{sources[slug].name}' and '{team_file.name}'. "
                    f"Each team slug must appear in only one file."
                )
            teams[slug] = team_config
            sources[slug] = team_file
    return teams


def flatten_teams(
    teams: dict, depth: int = 0, parent: str | None = None
) -> tuple[list[dict], list[str]]:
    """Recursively flatten nested team definitions.

    Returns (flat_list, type_errors) so callers learn about malformed entries
    instead of silently skipping them.
    """
    result: list[dict] = []
    errors: list[str] = []

    for slug, config in teams.items():
        if not isinstance(config, dict):
            errors.append(
                f"teams: Team '{slug}' configuration must be a mapping, "
                f"got {type(config).__name__!r}"
            )
            continue

        result.append(
            {"slug": slug, "config": config, "depth": depth, "parent": parent}
        )

        nested = config.get("teams")
        if nested is None:
            pass  # key absent or explicitly null — treat as no children
        elif isinstance(nested, dict):
            child_result, child_errors = flatten_teams(nested, depth + 1, slug)
            result.extend(child_result)
            errors.extend(child_errors)
        else:
            errors.append(
                f"teams: Team '{slug}' field 'teams' must be a mapping, "
                f"got {type(nested).__name__!r}"
            )

    return result, errors


def validate_teams(
    teams: dict,
    flat_teams: list[dict] | None = None,
    flat_errors: list[str] | None = None,
) -> tuple[list[str], list[str]]:
    """Validate teams configuration. Returns (errors, warnings).

    Pass pre-computed flat_teams / flat_errors to avoid re-flattening.
    """
    errors: list[str] = list(flat_errors or [])
    warnings: list[str] = []

    if not teams:
        return errors, warnings

    if flat_teams is None:
        flat_teams, type_errors = flatten_teams(teams)
        errors.extend(type_errors)

    # Check for duplicate slugs across the hierarchy
    seen: set[str] = set()
    for t in flat_teams:
        slug = t["slug"]
        if slug in seen:
            errors.append(f"teams: Duplicate team slug '{slug}' found across hierarchy")
        seen.add(slug)

    # Check max nesting depth
    for t in flat_teams:
        if t["depth"] > 2:
            errors.append(
                f"teams: Team '{t['slug']}' exceeds maximum nesting depth of 3 levels "
                f"(depth {t['depth'] + 1})"
            )

    # Field-level validation
    for t in flat_teams:
        slug = t["slug"]
        config = t["config"]

        # Slug format (GitHub normalises slugs; mismatches cause perpetual plan diff)
        if not _SLUG_RE.match(slug):
            errors.append(
                f"teams: Team slug '{slug}' contains invalid characters. "
                f"Use only lowercase letters, digits, and hyphens; "
                f"must not start or end with a hyphen (e.g. 'platform-team')."
            )

        if "description" not in config:
            errors.append(f"teams: Team '{slug}' missing required field 'description'")

        privacy = config.get("privacy")
        if privacy is not None:
            if not isinstance(privacy, str):
                errors.append(
                    f"teams: Team '{slug}' field 'privacy' must be a string, "
                    f"got {type(privacy).__name__!r}"
                )
            elif privacy not in VALID_TEAM_PRIVACIES:
                errors.append(
                    f"teams: Team '{slug}' has invalid privacy '{privacy}'. "
                    f"Valid values: {', '.join(VALID_TEAM_PRIVACIES)}"
                )

        # members / maintainers: must be list of strings when present
        for field in ("members", "maintainers"):
            value = config.get(field)
            if value is None:
                continue
            if not isinstance(value, list):
                errors.append(
                    f"teams: Team '{slug}' field '{field}' must be a list, "
                    f"got {type(value).__name__!r}"
                )
            elif not all(isinstance(u, str) for u in value):
                errors.append(
                    f"teams: Team '{slug}' field '{field}' must be a list of strings"
                )

        # Overlap check (only when both are valid lists)
        raw_members = config.get("members")
        raw_maintainers = config.get("maintainers")
        if isinstance(raw_members, list) and isinstance(raw_maintainers, list):
            overlap = set(raw_members) & set(raw_maintainers)
            if overlap:
                errors.append(
                    f"teams: Team '{slug}' has users in both members and maintainers: "
                    f"{', '.join(sorted(overlap))}"
                )

        # review_request_delegation: full type + value validation
        raw_delegation = config.get("review_request_delegation")
        if raw_delegation is not None:
            if not isinstance(raw_delegation, dict):
                errors.append(
                    f"teams: Team '{slug}' field 'review_request_delegation' must be "
                    f"a mapping, got {type(raw_delegation).__name__!r}"
                )
            else:
                delegation = raw_delegation

                enabled = delegation.get("enabled")
                if enabled is not None and not isinstance(enabled, bool):
                    errors.append(
                        f"teams: Team '{slug}' field "
                        f"'review_request_delegation.enabled' must be a boolean"
                    )

                algorithm = delegation.get("algorithm")
                if algorithm is not None:
                    if not isinstance(algorithm, str):
                        errors.append(
                            f"teams: Team '{slug}' field "
                            f"'review_request_delegation.algorithm' must be a string"
                        )
                    elif algorithm.upper() not in VALID_DELEGATION_ALGORITHMS:
                        errors.append(
                            f"teams: Team '{slug}' has invalid delegation algorithm "
                            f"'{algorithm}'. Valid values: "
                            f"{', '.join(VALID_DELEGATION_ALGORITHMS)}"
                        )

                member_count = delegation.get("member_count")
                if member_count is not None:
                    if not isinstance(member_count, int) or isinstance(
                        member_count, bool
                    ):
                        errors.append(
                            f"teams: Team '{slug}' field "
                            f"'review_request_delegation.member_count' must be an integer"
                        )
                    elif member_count <= 0:
                        errors.append(
                            f"teams: Team '{slug}' field "
                            f"'review_request_delegation.member_count' must be greater than 0"
                        )

                notify = delegation.get("notify")
                if notify is not None and not isinstance(notify, bool):
                    errors.append(
                        f"teams: Team '{slug}' field "
                        f"'review_request_delegation.notify' must be a boolean"
                    )

    return errors, warnings


def check_team_cross_references(
    repos: dict, groups: dict, managed_team_slugs: set
) -> list[str]:
    """Warn when repos/groups reference team slugs not in config/team/."""
    warnings = []

    if not managed_team_slugs:
        return warnings

    # Collect all referenced team slugs from repos and groups
    referenced = set()
    for repo_name, repo_config in repos.items():
        if isinstance(repo_config, dict):
            for slug in repo_config.get("teams", {}).keys():
                referenced.add((slug, f"repository '{repo_name}'"))

    for group_name, group_config in groups.items():
        if isinstance(group_config, dict):
            for slug in group_config.get("teams", {}).keys():
                referenced.add((slug, f"group '{group_name}'"))

    for slug, source in referenced:
        if slug not in managed_team_slugs:
            warnings.append(
                f"teams: {source} references team '{slug}' which is not defined in "
                f"config/team/ (may be managed externally)"
            )

    return warnings


def validate_membership(members: dict) -> list[str]:
    """Validate membership configuration."""
    errors = []

    for username, role in members.items():
        if not isinstance(username, str) or not username:
            errors.append(
                f"membership: Entry '{username}' has an invalid username (must be a non-empty string)"
            )
            continue

        if not isinstance(role, str):
            errors.append(
                f"membership: Member '{username}' has invalid role type '{type(role).__name__}' (must be a string)"
            )
        elif role not in VALID_MEMBERSHIP_ROLES:
            errors.append(
                f"membership: Member '{username}' has invalid role '{role}' "
                f"(valid roles: {', '.join(VALID_MEMBERSHIP_ROLES)})"
            )

    return errors


# Boolean fields on branch protection definitions
_BRANCH_PROTECTION_BOOL_FIELDS = [
    "enforce_admins",
    "allows_deletions",
    "allows_force_pushes",
    "lock_branch",
    "require_conversation_resolution",
    "require_signed_commits",
    "required_linear_history",
]

# Boolean fields inside required_pull_request_reviews
_PR_REVIEW_BOOL_FIELDS = [
    "dismiss_stale_reviews",
    "require_code_owner_reviews",
    "require_last_push_approval",
    "restrict_dismissals",
]


def validate_branch_protections(branch_protections: dict) -> list[str]:
    """Validate branch protection definitions from config/branch-protection/.

    Returns a list of error messages.
    """
    errors: list[str] = []

    for name, config in branch_protections.items():
        if not isinstance(config, dict):
            errors.append(
                f"branch-protection: '{name}' must be a mapping, "
                f"got {type(config).__name__}"
            )
            continue

        # pattern is the only required field
        pattern = config.get("pattern")
        if pattern is None:
            errors.append(
                f"branch-protection: '{name}' missing required field 'pattern'"
            )
        elif not isinstance(pattern, str):
            errors.append(
                f"branch-protection: '{name}' field 'pattern' must be a string, "
                f"got {type(pattern).__name__}"
            )

        # Validate boolean fields
        for field in _BRANCH_PROTECTION_BOOL_FIELDS:
            value = config.get(field)
            if value is not None and not isinstance(value, bool):
                errors.append(
                    f"branch-protection: '{name}' field '{field}' must be a boolean, "
                    f"got {type(value).__name__}"
                )

        # Validate required_pull_request_reviews sub-block
        pr_reviews = config.get("required_pull_request_reviews")
        if pr_reviews is not None:
            if not isinstance(pr_reviews, dict):
                errors.append(
                    f"branch-protection: '{name}' field 'required_pull_request_reviews' "
                    f"must be a mapping, got {type(pr_reviews).__name__}"
                )
            else:
                count = pr_reviews.get("required_approving_review_count")
                if count is not None:
                    if not isinstance(count, int) or isinstance(count, bool):
                        errors.append(
                            f"branch-protection: '{name}' field "
                            f"'required_pull_request_reviews.required_approving_review_count' "
                            f"must be an integer"
                        )
                    elif count < 0:
                        errors.append(
                            f"branch-protection: '{name}' field "
                            f"'required_pull_request_reviews.required_approving_review_count' "
                            f"must be non-negative"
                        )
                for field in _PR_REVIEW_BOOL_FIELDS:
                    value = pr_reviews.get(field)
                    if value is not None and not isinstance(value, bool):
                        errors.append(
                            f"branch-protection: '{name}' field "
                            f"'required_pull_request_reviews.{field}' must be a boolean, "
                            f"got {type(value).__name__}"
                        )

        # Validate required_status_checks sub-block
        status_checks = config.get("required_status_checks")
        if status_checks is not None:
            if not isinstance(status_checks, dict):
                errors.append(
                    f"branch-protection: '{name}' field 'required_status_checks' "
                    f"must be a mapping, got {type(status_checks).__name__}"
                )
            else:
                strict = status_checks.get("strict")
                if strict is not None and not isinstance(strict, bool):
                    errors.append(
                        f"branch-protection: '{name}' field "
                        f"'required_status_checks.strict' must be a boolean, "
                        f"got {type(strict).__name__}"
                    )
                contexts = status_checks.get("contexts")
                if contexts is not None and not isinstance(contexts, list):
                    errors.append(
                        f"branch-protection: '{name}' field "
                        f"'required_status_checks.contexts' must be a list, "
                        f"got {type(contexts).__name__}"
                    )

        # Validate restrict_pushes sub-block
        restrict_pushes = config.get("restrict_pushes")
        if restrict_pushes is not None:
            if not isinstance(restrict_pushes, dict):
                errors.append(
                    f"branch-protection: '{name}' field 'restrict_pushes' "
                    f"must be a mapping, got {type(restrict_pushes).__name__}"
                )
            else:
                blocks = restrict_pushes.get("blocks_creations")
                if blocks is not None and not isinstance(blocks, bool):
                    errors.append(
                        f"branch-protection: '{name}' field "
                        f"'restrict_pushes.blocks_creations' must be a boolean, "
                        f"got {type(blocks).__name__}"
                    )

    return errors


def validate_branch_protection_references(
    repos: dict, groups: dict, branch_protections: dict
) -> list[str]:
    """Validate that branch_protections: references in groups and repos resolve.

    Returns a list of error messages.
    """
    errors: list[str] = []

    # Check group references
    for group_name, group_config in groups.items():
        if not isinstance(group_config, dict):
            continue
        for ref in group_config.get("branch_protections", []):
            if not isinstance(ref, str):
                errors.append(
                    f"groups: Group '{group_name}' has invalid branch_protections entry "
                    f"'{ref}' (must be a string)"
                )
            elif ref not in branch_protections:
                errors.append(
                    f"groups: Group '{group_name}' references unknown branch protection "
                    f"'{ref}' — not defined in config/branch-protection/"
                )

    # Check repo references
    for repo_name, repo_config in repos.items():
        if not isinstance(repo_config, dict):
            continue
        for ref in repo_config.get("branch_protections", []):
            if not isinstance(ref, str):
                errors.append(
                    f"repositories: Repository '{repo_name}' has invalid branch_protections "
                    f"entry '{ref}' (must be a string)"
                )
            elif ref not in branch_protections:
                errors.append(
                    f"repositories: Repository '{repo_name}' references unknown branch "
                    f"protection '{ref}' — not defined in config/branch-protection/"
                )

    return errors


def resolve_effective_visibility(repo_config: dict, groups: dict) -> str:
    """Resolve a repository's effective visibility after group inheritance.

    Mirrors the Terraform merge order in local.merged_configs: groups are applied in
    order with later groups overriding earlier ones, then the repo-level key wins.
    Defaults to 'private', matching local.repo_visibility.
    """
    visibility = "private"

    for group_name in repo_config.get("groups", []) or []:
        group_config = groups.get(group_name)
        if isinstance(group_config, dict) and group_config.get("visibility"):
            visibility = group_config["visibility"]

    if repo_config.get("visibility"):
        visibility = repo_config["visibility"]

    return visibility


def validate_branch_protection_tier(
    repos: dict, groups: dict, subscription: str
) -> list[str]:
    """Warn when branch protections are configured for private repos on the free tier.

    GitHub offers protected branches on private repositories only for paid plans, so
    Terraform skips them on free. Surfacing this before plan avoids a silent no-op.

    Returns a list of warning messages.
    """
    if subscription != "free":
        return []

    warnings: list[str] = []

    for repo_name, repo_config in repos.items():
        if not isinstance(repo_config, dict):
            continue

        has_protections = bool(repo_config.get("branch_protections")) or any(
            isinstance(groups.get(g), dict) and groups[g].get("branch_protections")
            for g in repo_config.get("groups", []) or []
        )
        if not has_protections:
            continue

        if resolve_effective_visibility(repo_config, groups) != "public":
            warnings.append(
                f"repositories: Repository '{repo_name}' is private and has branch "
                f"protections, but protected branches require a paid GitHub plan on "
                f"private repositories — they will be skipped by Terraform"
            )

    return warnings


def _repo_actions_config(repo_config: dict, groups: dict) -> dict | None:
    """Resolve a repository's own actions config after group inheritance.

    Mirrors the Terraform merge order: later groups override earlier ones,
    then the repo-level key wins. Returns None if no actions config applies.
    """
    actions_config: dict | None = None

    for group_name in repo_config.get("groups", []) or []:
        group_config = groups.get(group_name)
        if isinstance(group_config, dict) and group_config.get("actions"):
            actions_config = group_config["actions"]

    if repo_config.get("actions"):
        actions_config = repo_config["actions"]

    return actions_config


def validate_actions_tier_conflict(
    repos: dict, groups: dict, org_actions: dict | None
) -> list[str]:
    """Detect a guaranteed-fail combination: org allowed_actions=selected plus any
    repo-level allowed_actions config.

    Verified empirically against the live GitHub API (not inferred from docs):
    once an organization sets allowed_actions=selected, GitHub rejects every
    repository-level PUT to actions/permissions/selected-actions with an
    unconditional 409 Conflict — even when the repo's requested config is
    byte-identical to the org's. This holds regardless of what allowed_actions
    value the repo requests (all/local_only/selected); only omitting a
    repo-level actions block entirely avoids the 409, in which case the repo
    silently inherits the org's selected list. This is an apply-time hard
    failure, not a silent skip, so it is reported as an error.

    Returns a list of error messages.
    """
    if not org_actions or org_actions.get("allowed_actions") != "selected":
        return []

    errors: list[str] = []

    for repo_name, repo_config in repos.items():
        if not isinstance(repo_config, dict):
            continue

        repo_actions = _repo_actions_config(repo_config, groups)
        if repo_actions:
            errors.append(
                f"repositories: Repository '{repo_name}' has a repository-level "
                f"'actions:' config, but the organization sets allowed_actions=selected "
                f"in config.yml. GitHub unconditionally rejects repo-level actions "
                f"permissions with a 409 Conflict once the org uses 'selected' — remove "
                f"the repo/group-level 'actions:' block; the repository will inherit the "
                f"organization's allowed list automatically."
            )

    return errors


def load_secret_files(directory: Path) -> dict:
    """Load config/secret/*.yml keyed by file name (kept per file to check each file's keys)."""
    if not directory.exists():
        return {}
    return {p.name: load_yaml(p) for p in sorted(directory.glob("*.yml"))}


def validate_secret_name(label: str, name) -> list[str]:
    """Names must match GitHub's rules: upper-case, no GITHUB_ prefix."""
    if (
        not isinstance(name, str)
        or not SECRET_NAME_RE.fullmatch(name)
        or name.startswith("GITHUB_")
    ):
        return [
            f"{label}: name '{name}' must match ^[A-Z_][A-Z0-9_]*$ and must not start with GITHUB_"
        ]
    return []


def validate_secret_entries(
    label: str, entries, kind: str, allowed_keys: set[str]
) -> list[str]:
    """Check a name -> definition map.

    kind is 'secret' (value must be an env:VAR_NAME reference) or 'variable' (plaintext
    scalar). Error messages never echo the value, since a literal secret may be present.
    """
    if not isinstance(entries, dict):
        return [f"{label}: must be a mapping of name to definition"]

    errors = []
    for name, entry in entries.items():
        entry_label = f"{label} '{name}'"
        errors.extend(validate_secret_name(label, name))
        if not isinstance(entry, dict):
            errors.append(f"{entry_label}: definition must be a mapping with a 'value'")
            continue
        for key in sorted(set(entry) - allowed_keys, key=str):
            errors.append(f"{entry_label}: unknown key '{key}'")

        value = entry.get("value")
        if kind == "secret":
            if not isinstance(value, str) or not SECRET_REF_RE.fullmatch(value):
                errors.append(
                    f"{entry_label}: 'value' must be an env:VAR_NAME reference; "
                    "the secret itself is supplied through the secret_values variable"
                )
        elif value is None or isinstance(value, (dict, list)):
            errors.append(f"{entry_label}: 'value' must be a string, number, or boolean")
    return errors


def validate_org_secret_files(files: dict, repo_names: set) -> tuple[list, list]:
    """Validate config/secret/*.yml. Returns (errors, warnings).

    Unknown top-level keys are errors: Terraform ignores them, so a typo such as
    'actions_secret' would otherwise silently drop every secret in the file.
    """
    errors: list[str] = []
    warnings: list[str] = []

    for filename, data in files.items():
        if not data:
            continue  # empty or comment-only file
        label_file = f"config/secret/{filename}"
        if not isinstance(data, dict):
            errors.append(f"{label_file}: top level must be a mapping")
            continue

        for key in data:
            if key not in VALID_ORG_SECRET_TYPES:
                errors.append(
                    f"{label_file}: unknown key '{key}' "
                    f"(expected one of: {', '.join(VALID_ORG_SECRET_TYPES)})"
                )

        for key in VALID_ORG_SECRET_TYPES:
            if data.get(key) is None:
                continue
            entries = data[key]
            label = f"{label_file} {key}"
            kind = "variable" if key == "actions_variables" else "secret"
            errors.extend(
                validate_secret_entries(
                    label, entries, kind, {"value", "visibility", "selected_repositories"}
                )
            )
            if not isinstance(entries, dict):
                continue
            for name, entry in entries.items():
                if not isinstance(entry, dict):
                    continue
                entry_label = f"{label} '{name}'"
                visibility = entry.get("visibility")
                selected = entry.get("selected_repositories")
                if visibility not in VALID_SECRET_VISIBILITIES:
                    errors.append(
                        f"{entry_label}: 'visibility' must be one of: "
                        f"{', '.join(VALID_SECRET_VISIBILITIES)}"
                    )
                elif visibility == "selected":
                    if not isinstance(selected, list) or not all(
                        isinstance(r, str) for r in selected
                    ):
                        errors.append(
                            f"{entry_label}: visibility 'selected' requires "
                            "'selected_repositories' as a list of repository names"
                        )
                    else:
                        for repo in selected:
                            if repo not in repo_names:
                                errors.append(
                                    f"{entry_label}: selected_repositories references "
                                    f"'{repo}' which is not defined in config/repository/"
                                )
                elif "selected_repositories" in entry:
                    warnings.append(
                        f"{entry_label}: 'selected_repositories' is ignored unless "
                        f"visibility is 'selected' (currently '{visibility}')"
                    )

    return errors, warnings


def validate_repo_secret_blocks(label: str, config) -> list[str]:
    """Validate a group's or repository's `secrets:` and `variables:` blocks."""
    if not isinstance(config, dict):
        return []

    errors: list[str] = []
    secrets_block = config.get("secrets")
    if secrets_block is not None:
        if not isinstance(secrets_block, dict):
            errors.append(f"{label}: 'secrets' must be a mapping")
        else:
            for key in secrets_block:
                if key not in ("actions", "dependabot"):
                    errors.append(
                        f"{label}: unknown key 'secrets.{key}' (expected: actions, dependabot)"
                    )
            for key in ("actions", "dependabot"):
                if secrets_block.get(key) is not None:
                    errors.extend(
                        validate_secret_entries(
                            f"{label} secrets.{key}", secrets_block[key], "secret", {"value"}
                        )
                    )

    variables_block = config.get("variables")
    if variables_block is not None:
        if not isinstance(variables_block, dict):
            errors.append(f"{label}: 'variables' must be a mapping")
        else:
            for key in variables_block:
                if key != "actions":
                    errors.append(
                        f"{label}: unknown key 'variables.{key}' (expected: actions)"
                    )
            if variables_block.get("actions") is not None:
                errors.extend(
                    validate_secret_entries(
                        f"{label} variables.actions",
                        variables_block["actions"],
                        "variable",
                        {"value"},
                    )
                )
    return errors


def validate_all_repo_secret_blocks(groups: dict, repos: dict) -> list[str]:
    """Run validate_repo_secret_blocks over every group and repository."""
    errors: list[str] = []
    for name, config in groups.items():
        errors.extend(validate_repo_secret_blocks(f"group '{name}'", config))
    for name, config in repos.items():
        errors.extend(validate_repo_secret_blocks(f"repository '{name}'", config))
    return errors


def _validate_string_list(label: str, value) -> list[str]:
    """Check that value is a list of non-empty strings; None is treated as empty."""
    if value is None:
        return []
    if not isinstance(value, list) or not all(
        isinstance(v, str) and v for v in value
    ):
        return [f"{label}: must be a list of non-empty strings"]
    return []


def validate_environment(label: str, name, env) -> list[str]:
    """Validate one entry of an `environments:` block.

    Mirrors the Terraform preconditions on github_repository_environment (mutual
    exclusion, patterns need custom_branch_policies, wait_timer range) and the
    secret/variable rules of repository-level blocks.
    """
    env_label = f"{label} environment '{name}'"
    if not isinstance(name, str) or not name:
        return [f"{label}: environment names must be non-empty strings"]
    if env is None:
        return []
    if not isinstance(env, dict):
        return [f"{env_label}: must be a mapping"]

    errors: list[str] = []
    for key in sorted(set(env) - VALID_ENVIRONMENT_KEYS, key=str):
        errors.append(f"{env_label}: unknown key '{key}'")

    wait_timer = env.get("wait_timer")
    if wait_timer is not None and (
        isinstance(wait_timer, bool)
        or not isinstance(wait_timer, int)
        or not 0 <= wait_timer <= MAX_ENVIRONMENT_WAIT_TIMER
    ):
        errors.append(
            f"{env_label}: 'wait_timer' must be an integer between 0 and "
            f"{MAX_ENVIRONMENT_WAIT_TIMER} minutes"
        )

    for key in ("can_admins_bypass", "prevent_self_review"):
        if env.get(key) is not None and not isinstance(env[key], bool):
            errors.append(f"{env_label}: '{key}' must be a boolean")

    reviewers = env.get("reviewers")
    if reviewers is not None:
        if not isinstance(reviewers, dict):
            errors.append(f"{env_label}: 'reviewers' must be a mapping")
        else:
            for key in sorted(set(reviewers) - VALID_ENVIRONMENT_REVIEWER_KEYS, key=str):
                errors.append(
                    f"{env_label}: unknown key 'reviewers.{key}' (expected: users, teams)"
                )
            total = 0
            for key in ("users", "teams"):
                entries = reviewers.get(key)
                list_errors = _validate_string_list(
                    f"{env_label} reviewers.{key}", entries
                )
                errors.extend(list_errors)
                if not list_errors and entries:
                    total += len(entries)
            if total > MAX_ENVIRONMENT_REVIEWERS:
                errors.append(
                    f"{env_label}: {total} reviewers listed, GitHub allows at most "
                    f"{MAX_ENVIRONMENT_REVIEWERS} per environment"
                )

    policy = env.get("deployment_branch_policy")
    if policy is not None:
        if not isinstance(policy, dict):
            errors.append(f"{env_label}: 'deployment_branch_policy' must be a mapping")
        else:
            policy_label = f"{env_label} deployment_branch_policy"
            for key in sorted(set(policy) - VALID_DEPLOYMENT_BRANCH_POLICY_KEYS, key=str):
                errors.append(f"{policy_label}: unknown key '{key}'")
            for key in ("protected_branches", "custom_branch_policies"):
                if policy.get(key) is not None and not isinstance(policy[key], bool):
                    errors.append(f"{policy_label}: '{key}' must be a boolean")
            protected = policy.get("protected_branches") is True
            custom = policy.get("custom_branch_policies") is True
            if protected and custom:
                errors.append(
                    f"{policy_label}: 'protected_branches' and 'custom_branch_policies' "
                    "are mutually exclusive"
                )
            if (
                custom
                and not policy.get("branch_patterns")
                and not policy.get("tag_patterns")
            ):
                errors.append(
                    f"{policy_label}: 'custom_branch_policies: true' needs at least one "
                    "entry in 'branch_patterns' or 'tag_patterns', otherwise no branch "
                    "or tag can deploy"
                )
            for key in ("branch_patterns", "tag_patterns"):
                patterns = policy.get(key)
                errors.extend(_validate_string_list(f"{policy_label} {key}", patterns))
                if patterns and not custom:
                    errors.append(
                        f"{policy_label}: '{key}' requires 'custom_branch_policies: true'"
                    )

    if env.get("secrets") is not None:
        errors.extend(
            validate_secret_entries(
                f"{env_label} secrets", env["secrets"], "secret", {"value"}
            )
        )
    if env.get("variables") is not None:
        errors.extend(
            validate_secret_entries(
                f"{env_label} variables", env["variables"], "variable", {"value"}
            )
        )
    return errors


def validate_environment_blocks(label: str, config) -> list[str]:
    """Validate a group's or repository's `environments:` block."""
    if not isinstance(config, dict) or config.get("environments") is None:
        return []

    environments = config["environments"]
    if not isinstance(environments, dict):
        return [f"{label}: 'environments' must be a mapping of name to definition"]

    errors: list[str] = []
    for name, env in environments.items():
        errors.extend(validate_environment(label, name, env))
    return errors


def validate_all_environment_blocks(groups: dict, repos: dict) -> list[str]:
    """Run validate_environment_blocks over every group and repository."""
    errors: list[str] = []
    for name, config in groups.items():
        errors.extend(validate_environment_blocks(f"group '{name}'", config))
    for name, config in repos.items():
        errors.extend(validate_environment_blocks(f"repository '{name}'", config))
    return errors


def validate_environments_tier(
    repos: dict, groups: dict, subscription: str
) -> list[str]:
    """Warn when environments are configured for private repos on the free tier.

    Environments on private repositories need a paid plan, so Terraform skips them
    (whole environments, secrets and variables included) on free and reports them in
    the skipped_environments output. Surfacing this before plan avoids a silent no-op.

    Returns a list of warning messages.
    """
    if subscription != "free":
        return []

    warnings: list[str] = []

    for repo_name, repo_config in repos.items():
        if not isinstance(repo_config, dict):
            continue

        has_environments = bool(repo_config.get("environments")) or any(
            isinstance(groups.get(g), dict) and groups[g].get("environments")
            for g in repo_config.get("groups", []) or []
        )
        if not has_environments:
            continue

        if resolve_effective_visibility(repo_config, groups) != "public":
            warnings.append(
                f"repositories: Repository '{repo_name}' is private and has "
                f"environments, but environments require a paid GitHub plan on "
                f"private repositories — they will be skipped by Terraform"
            )

    return warnings


def validate_secret_scanning_keys(label: str, config) -> list[str]:
    """Validate the secret scanning booleans of one group or repository entry."""
    if not isinstance(config, dict):
        return []

    errors: list[str] = []
    for key in SECRET_SCANNING_KEYS:
        value = config.get(key)
        # null is allowed: it leaves the setting unmanaged, like an absent key
        if value is not None and not isinstance(value, bool):
            errors.append(
                f"{label}: '{key}' must be a boolean (true or false), got {value!r}"
            )
    return errors


def validate_all_secret_scanning_keys(groups: dict, repos: dict) -> list[str]:
    """Run validate_secret_scanning_keys over every group and repository."""
    errors: list[str] = []
    for name, config in groups.items():
        errors.extend(validate_secret_scanning_keys(f"group '{name}'", config))
    for name, config in repos.items():
        errors.extend(validate_secret_scanning_keys(f"repository '{name}'", config))
    return errors


def resolve_effective_setting(repo_config: dict, groups: dict, key: str):
    """Resolve a scalar key after group inheritance, None when no one sets it.

    Same order as local.merged_configs in yaml-config.tf: later groups override earlier
    ones, then the repository value wins.
    """
    value = None

    for group_name in repo_config.get("groups", []) or []:
        group_config = groups.get(group_name)
        if isinstance(group_config, dict) and key in group_config:
            value = group_config[key]

    if key in repo_config:
        value = repo_config[key]

    return value


def validate_secret_scanning_license(repos: dict, groups: dict) -> list[str]:
    """Warn when secret scanning is enabled on a private or internal repository.

    Secret scanning and push protection are free on public repositories. Private and
    internal repositories need a GitHub Secret Protection license, and the apply fails
    without it. The module cannot read the license, so the warning is on every tier.

    Returns a list of warning messages.
    """
    warnings: list[str] = []

    for repo_name, repo_config in repos.items():
        if not isinstance(repo_config, dict):
            continue

        enabled = [
            key
            for key in SECRET_SCANNING_KEYS
            if resolve_effective_setting(repo_config, groups, key) is True
        ]
        visibility = resolve_effective_visibility(repo_config, groups)
        if enabled and visibility != "public":
            warnings.append(
                f"repositories: Repository '{repo_name}' is {visibility} and enables "
                f"{', '.join(enabled)}: the apply fails unless the organization has a "
                f"GitHub Secret Protection license"
            )

    return warnings


def custom_properties_supported(config: dict) -> bool:
    """Whether Terraform manages custom properties: organizations only, on any tier.

    Mirrors local.custom_properties_supported in yaml-config.tf.
    """
    return bool(config.get("is_organization", True))


def _scalar_text(value) -> str | None:
    """The text Terraform's tostring() gives a YAML scalar; None for anything else."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (str, int, float)):
        return str(value)
    return None


def load_custom_property_files(directory: Path) -> dict:
    """Load config/custom-property/*.yml keyed by file name (kept per file to spot duplicates)."""
    if not directory.exists():
        return {}
    return {p.name: load_yaml(p) for p in sorted(directory.glob("*.yml"))}


def merge_custom_property_definitions(files: dict) -> dict:
    """Merge the per-file definitions the way yaml-config.tf does: last file wins by name."""
    merged: dict = {}
    for data in files.values():
        if isinstance(data, dict):
            merged.update(data)
    return merged


def validate_custom_property_definition(name, definition) -> list[str]:
    """Validate one custom property definition.

    Mirrors the preconditions on github_organization_custom_properties.
    """
    if not isinstance(name, str) or not name:
        return [f"custom property names must be non-empty strings (got '{name}')"]
    label = f"custom property '{name}'"
    if not isinstance(definition, dict):
        return [f"{label}: definition must be a mapping with a 'value_type'"]

    errors = []
    for key in sorted(set(definition) - VALID_CUSTOM_PROPERTY_KEYS, key=str):
        errors.append(f"{label}: unknown key '{key}'")

    value_type = definition.get("value_type")
    valid_type = value_type in VALID_CUSTOM_PROPERTY_TYPES
    if not valid_type:
        errors.append(
            f"{label}: 'value_type' must be one of: {', '.join(VALID_CUSTOM_PROPERTY_TYPES)}"
        )

    description = definition.get("description")
    if description is not None and not isinstance(description, str):
        errors.append(f"{label}: 'description' must be a string")
    required = definition.get("required")
    if required is not None and not isinstance(required, bool):
        errors.append(f"{label}: 'required' must be true or false")
    editor = definition.get("values_editable_by")
    if editor is not None and editor not in VALID_CUSTOM_PROPERTY_EDITORS:
        errors.append(
            f"{label}: 'values_editable_by' must be one of: "
            f"{', '.join(VALID_CUSTOM_PROPERTY_EDITORS)}"
        )

    allowed = definition.get("allowed_values")
    allowed_text: list[str] = []
    if allowed is not None:
        texts = [_scalar_text(v) for v in allowed] if isinstance(allowed, list) else []
        if not isinstance(allowed, list) or any(t is None or t == "" for t in texts):
            errors.append(f"{label}: 'allowed_values' must be a list of non-empty strings")
        else:
            allowed_text = texts

    is_select = value_type in SELECT_CUSTOM_PROPERTY_TYPES
    if is_select and allowed in (None, []):
        errors.append(
            f"{label}: select types need a non-empty 'allowed_values' list"
        )
    elif valid_type and not is_select and allowed_text:
        errors.append(
            f"{label}: 'allowed_values' only applies to single_select and multi_select properties"
        )

    default = definition.get("default_value")
    if default is not None:
        default_text = _scalar_text(default)
        if default_text is None:
            errors.append(f"{label}: 'default_value' must be a string, number, or boolean")
        elif is_select and default_text not in allowed_text:
            errors.append(
                f"{label}: 'default_value' must be one of 'allowed_values' for select types"
            )
        elif value_type == "true_false" and default_text not in ("true", "false"):
            errors.append(f"{label}: 'default_value' must be true or false for true_false")
    return errors


def validate_custom_property_files(files: dict) -> tuple[list, list]:
    """Validate config/custom-property/*.yml. Returns (errors, warnings)."""
    errors: list[str] = []
    warnings: list[str] = []
    seen: dict = {}

    for filename, data in files.items():
        if not data:
            continue  # empty or comment-only file
        label_file = f"config/custom-property/{filename}"
        if not isinstance(data, dict):
            errors.append(f"{label_file}: top level must be a mapping of property name to definition")
            continue
        for name, definition in data.items():
            seen.setdefault(name, []).append(filename)
            errors.extend(
                f"{label_file}: {e}"
                for e in validate_custom_property_definition(name, definition)
            )

    for name, filenames in seen.items():
        if len(filenames) > 1:
            warnings.append(
                f"custom property '{name}' is defined in {', '.join(filenames)} "
                f"- the last file ({filenames[-1]}) wins entirely"
            )
    return errors, warnings


def validate_custom_property_value(label: str, name, definition, value) -> list[str]:
    """Validate one assigned value against its property definition.

    Mirrors the preconditions on github_repository_custom_property: scalars and lists are
    accepted, single-value types take exactly one value, select values must be allowed.
    """
    prop = f"{label}: custom property '{name}'"
    if value is None:
        return [f"{prop} needs a value"]

    items = value if isinstance(value, list) else [value]
    texts = [_scalar_text(v) for v in items]
    if any(t is None for t in texts):
        return [f"{prop}: the value must be a string, number, boolean, or a list of those"]
    if not texts:
        return [f"{prop}: at least one value is required"]

    value_type = definition.get("value_type") if isinstance(definition, dict) else None
    errors = []
    if value_type != "multi_select" and len(texts) > 1:
        errors.append(
            f"{prop} is of type {value_type} and takes exactly one value; "
            "only multi_select properties take a list"
        )
    if value_type in SELECT_CUSTOM_PROPERTY_TYPES:
        allowed = definition.get("allowed_values")
        allowed_text = (
            [_scalar_text(v) for v in allowed] if isinstance(allowed, list) else []
        )
        bad = [t for t in texts if t not in allowed_text]
        if bad:
            errors.append(
                f"{prop}: {', '.join(repr(t) for t in bad)} not in the allowed values "
                f"({', '.join(str(t) for t in allowed_text)})"
            )
    elif value_type == "true_false" and any(t not in ("true", "false") for t in texts):
        errors.append(f"{prop} is of type true_false and takes true or false")
    return errors


def validate_custom_property_value_blocks(
    label: str, config, definitions: dict
) -> list[str]:
    """Validate a group's or repository's `custom_property_values:` block."""
    if not isinstance(config, dict) or config.get("custom_property_values") is None:
        return []

    block = config["custom_property_values"]
    if not isinstance(block, dict):
        return [
            f"{label}: 'custom_property_values' must be a mapping of property name to value"
        ]

    errors: list[str] = []
    for name, value in block.items():
        if name not in definitions:
            errors.append(
                f"{label}: custom property '{name}' is not defined in config/custom-property/"
            )
            continue
        errors.extend(
            validate_custom_property_value(label, name, definitions[name], value)
        )
    return errors


def validate_all_custom_property_value_blocks(
    groups: dict, repos: dict, definitions: dict
) -> list[str]:
    """Run validate_custom_property_value_blocks over every group and repository."""
    errors: list[str] = []
    for name, config in groups.items():
        errors.extend(
            validate_custom_property_value_blocks(f"group '{name}'", config, definitions)
        )
    for name, config in repos.items():
        errors.extend(
            validate_custom_property_value_blocks(
                f"repository '{name}'", config, definitions
            )
        )
    return errors


def effective_custom_property_names(repo_config: dict, groups: dict) -> set[str]:
    """Property names a repository sets after group inheritance (mirrors the Terraform merge)."""
    names: set[str] = set()
    for group_name in repo_config.get("groups", []) or []:
        group_config = groups.get(group_name)
        if isinstance(group_config, dict) and isinstance(
            group_config.get("custom_property_values"), dict
        ):
            names |= set(group_config["custom_property_values"])
    if isinstance(repo_config.get("custom_property_values"), dict):
        names |= set(repo_config["custom_property_values"])
    return names


def validate_required_custom_properties(
    repos: dict, groups: dict, definitions: dict
) -> list[str]:
    """Check that every required property has a value on every repository.

    GitHub applies a property's default_value to repositories without an explicit value, so
    only required properties without a default can be missing. Mirrors the precondition on
    github_organization_custom_properties.
    """
    errors: list[str] = []
    for name, definition in definitions.items():
        if (
            not isinstance(definition, dict)
            or definition.get("required") is not True
            or definition.get("default_value") is not None
        ):
            continue
        missing = sorted(
            repo_name
            for repo_name, repo_config in repos.items()
            if isinstance(repo_config, dict)
            and name not in effective_custom_property_names(repo_config, groups)
        )
        if missing:
            errors.append(
                f"custom property '{name}' is required and has no default_value, but "
                f"these repositories do not set it: {', '.join(missing)}. Set it in a "
                "group or repository custom_property_values, or add a default_value"
            )
    return errors


def validate_custom_properties_account(
    config: dict, repos: dict, groups: dict, definitions: dict
) -> list[str]:
    """Warn when custom properties are configured but Terraform will skip them.

    Terraform skips definitions and assignments for a personal account (is_organization:
    false) and reports the definitions in skipped_custom_properties. Surfacing this before
    plan avoids a silent no-op.

    Returns a list of warning messages.
    """
    if custom_properties_supported(config):
        return []

    warnings: list[str] = []

    if definitions:
        warnings.append(
            f"custom properties: {len(definitions)} definition(s) in config/custom-property/ "
            f"require an organization (is_organization is false) "
            f"- they will be skipped by Terraform and listed in skipped_custom_properties"
        )

    for repo_name, repo_config in repos.items():
        if not isinstance(repo_config, dict):
            continue
        if effective_custom_property_names(repo_config, groups):
            warnings.append(
                f"repositories: Repository '{repo_name}' sets custom_property_values, but "
                f"custom properties require an organization (is_organization is false) "
                f"- they will be skipped by Terraform"
            )

    return warnings


def main():
    """Main validation entry point."""
    strict = "--strict" in sys.argv

    # Parse --config-dir=path argument (optional). Without it the script only
    # ever validated the repository's own config/, so alternate config trees —
    # the e2e fixture, a consumer repository — were never checked.
    for arg in sys.argv[1:]:
        if arg.startswith("--config-dir="):
            target = Path(arg.split("=", 1)[1]).expanduser()
            if not target.is_dir():
                print(f"ERROR: --config-dir path is not a directory: {target}")
                sys.exit(1)
            set_config_dir(target)

    all_errors = []
    all_warnings: list[str] = []

    print("Validating configuration files...")
    print()

    # Check config.yml exists
    config_file = CONFIG_DIR / "config.yml"
    if not config_file.exists():
        all_errors.append("Missing required file: config/config.yml")

    # Check at least one directory has content
    if not GROUP_DIR.exists() and not (CONFIG_DIR / "groups.yml").exists():
        all_errors.append(
            "Missing group configuration: need config/group/ directory or config/groups.yml"
        )

    if not REPOSITORY_DIR.exists() and not (CONFIG_DIR / "repositories.yml").exists():
        all_errors.append(
            "Missing repository configuration: need config/repository/ directory or config/repositories.yml"
        )

    if not RULESET_DIR.exists() and not (CONFIG_DIR / "rulesets.yml").exists():
        all_errors.append(
            "Missing ruleset configuration: need config/ruleset/ directory or config/rulesets.yml"
        )

    if all_errors:
        for error in all_errors:
            print(f"ERROR: {error}")
        sys.exit(1)

    # Load all config files
    try:
        config = load_yaml(config_file)

        # Load from new directory structure or fall back to old single-file structure
        if GROUP_DIR.exists():
            groups = load_yaml_directory(GROUP_DIR)
        else:
            groups = load_yaml(CONFIG_DIR / "groups.yml")

        if REPOSITORY_DIR.exists():
            repos = load_repository_config(REPOSITORY_DIR)
        else:
            repos = load_yaml(CONFIG_DIR / "repositories.yml")

        if RULESET_DIR.exists():
            rulesets = load_yaml_directory(RULESET_DIR)
        else:
            rulesets = load_yaml(CONFIG_DIR / "rulesets.yml")

        # Load teams (optional directory) with per-file duplicate detection
        if TEAM_DIR.exists():
            teams = load_team_directory(TEAM_DIR)
        else:
            teams = {}
        # Membership directory is optional (load_yaml_directory handles missing dir)
        try:
            members = load_yaml_directory(MEMBERSHIP_DIR)
        except (TypeError, AttributeError) as e:
            raise ValueError(
                f"Invalid membership configuration: each YAML file in {MEMBERSHIP_DIR} "
                "must contain a top-level mapping (username: role), not a list or scalar."
            ) from e
        # Load webhook definitions (optional directory)
        webhooks = load_yaml_directory(WEBHOOK_DIR) if WEBHOOK_DIR.exists() else {}
        # Load branch protection definitions (optional directory)
        branch_protections = (
            load_yaml_directory(BRANCH_PROTECTION_DIR)
            if BRANCH_PROTECTION_DIR.exists()
            else {}
        )
        # Load org-level secret/variable definitions (optional directory, kept per file)
        secret_files = load_secret_files(SECRET_DIR)
        # Load custom property definitions (optional directory, kept per file)
        custom_property_files = load_custom_property_files(CUSTOM_PROPERTY_DIR)
    except ValueError as e:
        print(f"ERROR: {e}")
        sys.exit(1)

    # Separate rulesets by scope for targeted validation
    repo_rulesets, org_rulesets = split_rulesets_by_scope(rulesets)
    org_ruleset_names = set(org_rulesets.keys())

    # Validate each config type
    config_errors, config_warnings = validate_config(config, webhooks)
    all_errors.extend(config_errors)
    all_warnings.extend(config_warnings)
    settings_errors, settings_warnings = validate_settings(config)
    all_errors.extend(settings_errors)
    all_warnings.extend(settings_warnings)
    all_errors.extend(validate_groups(groups, org_ruleset_names))
    all_warnings.extend(
        validate_unknown_keys(groups, VALID_GROUP_KEYS, "Group", "groups")
    )
    all_warnings.extend(
        validate_unknown_keys(
            repos, VALID_REPOSITORY_KEYS, "Repository", "repositories"
        )
    )
    all_errors.extend(validate_rulesets(rulesets))
    all_errors.extend(validate_membership(members))
    all_errors.extend(validate_branch_protections(branch_protections))
    all_errors.extend(
        validate_branch_protection_references(repos, groups, branch_protections)
    )
    all_warnings.extend(
        validate_branch_protection_tier(
            repos, groups, config.get("subscription", "free")
        )
    )
    all_errors.extend(
        validate_actions_tier_conflict(repos, groups, config.get("actions"))
    )
    secret_errors, secret_warnings = validate_org_secret_files(
        secret_files, set(repos.keys())
    )
    all_errors.extend(secret_errors)
    all_warnings.extend(secret_warnings)
    all_errors.extend(validate_all_repo_secret_blocks(groups, repos))
    all_errors.extend(validate_all_environment_blocks(groups, repos))
    all_warnings.extend(
        validate_environments_tier(repos, groups, config.get("subscription", "free"))
    )
    all_errors.extend(validate_all_secret_scanning_keys(groups, repos))
    all_warnings.extend(validate_secret_scanning_license(repos, groups))
    custom_property_errors, custom_property_warnings = validate_custom_property_files(
        custom_property_files
    )
    custom_property_definitions = merge_custom_property_definitions(
        custom_property_files
    )
    all_errors.extend(custom_property_errors)
    all_warnings.extend(custom_property_warnings)
    all_errors.extend(
        validate_all_custom_property_value_blocks(
            groups, repos, custom_property_definitions
        )
    )
    if custom_properties_supported(config):
        all_errors.extend(
            validate_required_custom_properties(
                repos, groups, custom_property_definitions
            )
        )
    all_warnings.extend(
        validate_custom_properties_account(
            config, repos, groups, custom_property_definitions
        )
    )

    # Print SCIM/SSO reminder when membership config is present
    if members:
        print(
            "⚠️  REMINDER: Membership config detected. Do NOT use membership management "
            "alongside SCIM/IdP provisioning (Okta, Azure AD, GitHub Enterprise SCIM). "
            "They will conflict and cause unpredictable membership changes.\n"
        )

    # Flatten once; pass into validate_teams so it isn't re-computed internally
    flat_teams, flat_errors = flatten_teams(teams) if teams else ([], [])

    team_errors, team_warnings = validate_teams(
        teams, flat_teams=flat_teams, flat_errors=flat_errors
    )
    all_errors.extend(team_errors)

    # Cross-reference check for team slugs (warnings only)
    team_xref_warnings = []
    if flat_teams:
        managed_slugs = {t["slug"] for t in flat_teams}
        team_xref_warnings = check_team_cross_references(repos, groups, managed_slugs)
    all_errors.extend(
        validate_repositories(repos, groups, repo_rulesets, org_ruleset_names)
    )

    # Warn about subscription tier and org rulesets
    subscription = config.get("subscription", "free")
    if org_rulesets and subscription in ("free", "pro"):
        print(
            f"WARNING: {len(org_rulesets)} org ruleset(s) defined but subscription is '{subscription}' "
            f"— org rulesets require 'team' or 'enterprise' and will be skipped by Terraform."
        )
        print()

    # Report warnings
    if all_warnings:
        print("Warnings:")
        print()
        for warning in all_warnings:
            print(f"  ⚠  {warning}")
        print()
        # --strict: treat warnings as errors
        if strict:
            print(f"Strict mode: {len(all_warnings)} warning(s) treated as error(s)")
            sys.exit(1)

    # Report warnings (non-fatal)
    if all_warnings:
        for warning in all_warnings:
            print(f"WARNING: {warning}")
        print()

    # Report results
    if all_errors:
        print("Validation FAILED:")
        print()
        for error in all_errors:
            print(f"  - {error}")
        print()
        print(f"Found {len(all_errors)} error(s)")
        sys.exit(1)
    else:
        print("Validation PASSED")
        print()
        print(f"  - Organization: {config.get('organization', 'not set')}")
        print(f"  - Subscription: {config.get('subscription', 'free')}")
        has_settings = "settings" in config
        print(f"  - Org settings: {'configured' if has_settings else 'not configured'}")
        print(f"  - Groups: {len(groups)}")
        print(f"  - Repositories: {len(repos)}")
        print(f"  - Rulesets: {len(rulesets)}")
        print(f"  - Branch protections: {len(branch_protections)}")
        print(f"  - Teams: {len(flat_teams)}")
        org_webhooks = config.get("org_webhooks", [])
        if org_webhooks:
            print(f"  - Org webhooks: {len(org_webhooks)} ({', '.join(org_webhooks)})")

        if members:
            print(f"  - Members: {len(members)}")

        security = config.get("security", {})
        sec_teams = (
            security.get("security_manager_teams", [])
            if isinstance(security, dict)
            else []
        )
        if sec_teams:
            print(f"  - Security manager teams: {len(sec_teams)}")

        # Print warnings (non-fatal)
        all_warnings = team_warnings
        if flat_teams:
            all_warnings.extend(team_xref_warnings)
        if all_warnings:
            print()
            print("Warnings:")
            for warning in all_warnings:
                print(f"  - {warning}")

        if members:
            print(f"  - Members: {len(members)}")
        print(f"  - Rulesets (repo-scoped): {len(repo_rulesets)}")
        if org_rulesets:
            print(f"  - Rulesets (org-scoped): {len(org_rulesets)}")
        sys.exit(0)


if __name__ == "__main__":
    main()
