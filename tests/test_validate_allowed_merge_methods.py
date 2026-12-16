"""Tests for allowed_merge_methods validation in validate-config.py.

allowed_merge_methods is a parameter of the pull_request rule: a non-empty list of
unique strings, each one of merge, squash or rebase. Omitting it, or setting it to
null, is valid and leaves the provider attribute alone.
"""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

# Make scripts/ importable
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

validate_config = importlib.import_module("validate-config")
validate_rulesets = validate_config.validate_rulesets


def _ruleset(allowed_merge_methods, scope=None, omit=False) -> dict:
    parameters = {"required_approving_review_count": 0}
    if not omit:
        parameters["allowed_merge_methods"] = allowed_merge_methods
    ruleset = {
        "target": "branch",
        "enforcement": "active",
        "conditions": {},
        "rules": [{"type": "pull_request", "parameters": parameters}],
    }
    if scope is not None:
        ruleset["scope"] = scope
    return {"protect": ruleset}


def _errors(allowed_merge_methods, scope=None) -> list[str]:
    return validate_rulesets(_ruleset(allowed_merge_methods, scope))


class TestValidValues:
    def test_single_method_accepted(self):
        assert _errors(["merge"]) == []

    def test_each_method_accepted(self):
        for method in ("merge", "squash", "rebase"):
            assert _errors([method]) == []

    def test_several_methods_accepted(self):
        assert _errors(["squash", "rebase"]) == []

    def test_all_methods_accepted(self):
        assert _errors(["merge", "squash", "rebase"]) == []

    def test_null_accepted(self):
        assert _errors(None) == []

    def test_omitted_accepted(self):
        assert validate_rulesets(_ruleset(None, omit=True)) == []


class TestInvalidValues:
    def test_string_rejected(self):
        errors = _errors("merge")
        assert len(errors) == 1
        assert "must be a list" in errors[0]

    def test_mapping_rejected(self):
        errors = _errors({"merge": True})
        assert len(errors) == 1
        assert "must be a list" in errors[0]

    def test_empty_list_rejected(self):
        errors = _errors([])
        assert len(errors) == 1
        assert "must not be empty" in errors[0]

    def test_unknown_method_rejected(self):
        errors = _errors(["fast-forward"])
        assert len(errors) == 1
        assert "'fast-forward'" in errors[0]
        assert "valid: merge, squash, rebase" in errors[0]

    def test_case_sensitive(self):
        errors = _errors(["Merge"])
        assert len(errors) == 1
        assert "'Merge'" in errors[0]

    def test_non_string_entry_rejected(self):
        errors = _errors(["merge", 1])
        assert len(errors) == 1
        assert "must be strings" in errors[0]

    def test_bool_and_mapping_entries_rejected(self):
        errors = _errors([True, {"a": 1}])
        assert len(errors) == 2
        assert all("must be strings" in e for e in errors)

    def test_duplicate_rejected(self):
        errors = _errors(["merge", "merge"])
        assert len(errors) == 1
        assert "'merge' more than once" in errors[0]

    def test_each_invalid_entry_reported(self):
        errors = _errors(["merge", "nope", "squash", "also-nope"])
        assert len(errors) == 2


class TestErrorMessages:
    """Messages name the ruleset and the offending value."""

    def test_message_names_ruleset_field_and_value(self):
        errors = _errors(["fast-forward"])
        assert "Ruleset 'protect'" in errors[0]
        assert "allowed_merge_methods" in errors[0]
        assert "'fast-forward'" in errors[0]


class TestOtherRules:
    def test_only_pull_request_rules_are_checked(self):
        ruleset = _ruleset(["merge"])
        ruleset["protect"]["rules"] = [
            {"type": "deletion", "parameters": {"allowed_merge_methods": ["bogus"]}}
        ]
        assert validate_rulesets(ruleset) == []

    def test_reviewer_and_merge_method_errors_both_reported(self):
        ruleset = _ruleset(["bogus"])
        ruleset["protect"]["rules"][0]["parameters"]["required_reviewers"] = "x"
        errors = validate_rulesets(ruleset)
        assert len(errors) == 2


class TestOrgScopedRulesets:
    """Organization rulesets go through the same validation."""

    def test_org_scoped_valid_accepted(self):
        assert _errors(["merge"], scope="organization") == []

    def test_org_scoped_invalid_rejected(self):
        errors = _errors(["fast-forward"], scope="organization")
        assert len(errors) == 1
        assert "Ruleset 'protect'" in errors[0]
        assert "'fast-forward'" in errors[0]


class TestTemplateOverrides:
    """Inline `rules` overrides in group/repository `rulesets:` entries are validated too."""

    @staticmethod
    def _override(allowed_merge_methods) -> dict:
        return {
            "template": "protect",
            "rules": [
                {
                    "type": "pull_request",
                    "parameters": {"allowed_merge_methods": allowed_merge_methods},
                }
            ],
        }

    def test_group_override_invalid_rejected(self):
        entry = self._override(["fast-forward"])
        errors = validate_config.validate_groups({"g": {"rulesets": [entry]}}, set())
        assert len(errors) == 1
        assert "'fast-forward'" in errors[0]
        assert "group 'g'" in errors[0]

    def test_group_override_valid_accepted(self):
        entry = self._override(["merge"])
        assert validate_config.validate_groups({"g": {"rulesets": [entry]}}, set()) == []

    def test_repository_override_empty_rejected(self):
        entry = self._override([])
        repos = {"r": {"description": "d", "groups": ["g"], "rulesets": [entry]}}
        errors = validate_config.validate_repositories(
            repos, {"g": {}}, {"protect": {}}, set()
        )
        assert len(errors) == 1
        assert "must not be empty" in errors[0]
        assert "repository 'r'" in errors[0]

    def test_repository_override_valid_accepted(self):
        entry = self._override(["squash", "rebase"])
        repos = {"r": {"description": "d", "groups": ["g"], "rulesets": [entry]}}
        errors = validate_config.validate_repositories(
            repos, {"g": {}}, {"protect": {}}, set()
        )
        assert errors == []
