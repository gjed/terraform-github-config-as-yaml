"""Tests for secret scanning validation in validate-config.py.

Covers the org settings rule (#106): the secret scanning keys are not tier-gated, only
members_can_create_internal_repositories is, and advanced_security needs a license the module
cannot see. Also covers the repository keys (#107): type checks and the license warning for
private and internal repositories.
"""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

import pytest

# Make scripts/ importable
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

validate_config = importlib.import_module("validate-config")
validate_settings = validate_config.validate_settings
validate_secret_scanning_keys = validate_config.validate_secret_scanning_keys
validate_all_secret_scanning_keys = validate_config.validate_all_secret_scanning_keys
validate_secret_scanning_license = validate_config.validate_secret_scanning_license
validate_unknown_keys = validate_config.validate_unknown_keys
VALID_GROUP_KEYS = validate_config.VALID_GROUP_KEYS
VALID_REPOSITORY_KEYS = validate_config.VALID_REPOSITORY_KEYS


def _settings(tier: str, **extra) -> tuple[list[str], list[str]]:
    config = {
        "subscription": tier,
        "settings": {"billing_email": "billing@example.com", **extra},
    }
    return validate_settings(config)


class TestOrgSecretScanningSettings:
    @pytest.mark.parametrize("tier", ["free", "pro", "team", "enterprise"])
    def test_secret_scanning_keys_are_valid_and_silent_on_every_tier(self, tier):
        errors, warnings = _settings(
            tier,
            secret_scanning_enabled_for_new_repositories=True,
            secret_scanning_push_protection_enabled_for_new_repositories=True,
        )
        assert errors == []
        assert warnings == []

    @pytest.mark.parametrize("tier", ["free", "pro", "team"])
    def test_advanced_security_warns_on_non_enterprise_tiers(self, tier):
        errors, warnings = _settings(
            tier, advanced_security_enabled_for_new_repositories=True
        )
        assert errors == []
        assert len(warnings) == 1
        assert "advanced_security_enabled_for_new_repositories" in warnings[0]
        assert "license" in warnings[0]
        assert tier in warnings[0]

    def test_advanced_security_false_does_not_warn(self):
        _, warnings = _settings(
            "team", advanced_security_enabled_for_new_repositories=False
        )
        assert warnings == []

    def test_advanced_security_on_enterprise_does_not_warn(self):
        _, warnings = _settings(
            "enterprise", advanced_security_enabled_for_new_repositories=True
        )
        assert warnings == []

    @pytest.mark.parametrize("tier", ["free", "pro", "team"])
    def test_internal_repositories_still_skipped_on_non_enterprise(self, tier):
        _, warnings = _settings(tier, members_can_create_internal_repositories=True)
        assert len(warnings) == 1
        assert "members_can_create_internal_repositories" in warnings[0]
        assert "skipped" in warnings[0]

    def test_only_internal_repositories_is_listed_as_skipped(self):
        _, warnings = _settings(
            "team",
            secret_scanning_enabled_for_new_repositories=True,
            members_can_create_internal_repositories=True,
        )
        assert len(warnings) == 1
        assert "secret_scanning_enabled_for_new_repositories" not in warnings[0]

    def test_internal_repositories_on_enterprise_does_not_warn(self):
        _, warnings = _settings(
            "enterprise", members_can_create_internal_repositories=True
        )
        assert warnings == []


class TestRepositoryKeys:
    @pytest.mark.parametrize("key", ["secret_scanning", "secret_scanning_push_protection"])
    def test_keys_are_known_group_and_repository_keys(self, key):
        assert key in VALID_GROUP_KEYS
        assert key in VALID_REPOSITORY_KEYS

    def test_known_keys_raise_no_unknown_key_warning(self):
        entries = {"r": {"secret_scanning": True, "secret_scanning_push_protection": False}}
        assert validate_unknown_keys(entries, VALID_REPOSITORY_KEYS, "Repository", "r") == []

    @pytest.mark.parametrize("value", [True, False, None])
    def test_booleans_and_null_are_valid(self, value):
        config = {"secret_scanning": value, "secret_scanning_push_protection": value}
        assert validate_secret_scanning_keys("repository 'r'", config) == []

    def test_absent_keys_are_valid(self):
        assert validate_secret_scanning_keys("repository 'r'", {}) == []

    @pytest.mark.parametrize("value", ["true", "yes", 1, [True], {"enabled": True}])
    def test_non_boolean_is_an_error(self, value):
        errors = validate_secret_scanning_keys(
            "repository 'r'", {"secret_scanning_push_protection": value}
        )
        assert len(errors) == 1
        assert "secret_scanning_push_protection" in errors[0]
        assert "repository 'r'" in errors[0]

    def test_both_keys_are_checked(self):
        errors = validate_secret_scanning_keys(
            "group 'g'", {"secret_scanning": "x", "secret_scanning_push_protection": "y"}
        )
        assert len(errors) == 2

    def test_validates_groups_and_repositories(self):
        errors = validate_all_secret_scanning_keys(
            {"g": {"secret_scanning": "x"}, "ok": {"secret_scanning": True}},
            {"r": {"secret_scanning_push_protection": 1}, "plain": {}},
        )
        assert len(errors) == 2
        assert any("group 'g'" in e for e in errors)
        assert any("repository 'r'" in e for e in errors)

    def test_non_mapping_entries_are_ignored(self):
        assert validate_all_secret_scanning_keys({"g": None}, {"r": "x"}) == []


class TestSecretScanningLicense:
    GROUPS = {
        "public": {"visibility": "public", "secret_scanning": True},
        "private": {"visibility": "private", "secret_scanning": True},
        "internal": {"visibility": "internal", "secret_scanning_push_protection": True},
        "plain": {},
    }

    def _warnings(self, repos):
        return validate_secret_scanning_license(repos, self.GROUPS)

    def test_public_repository_does_not_warn(self):
        assert self._warnings({"r": {"groups": ["public"]}}) == []

    def test_private_repository_warns(self):
        warnings = self._warnings({"r": {"groups": ["private"]}})
        assert len(warnings) == 1
        assert "'r'" in warnings[0]
        assert "private" in warnings[0]
        assert "secret_scanning" in warnings[0]
        assert "license" in warnings[0]

    def test_internal_repository_warns(self):
        warnings = self._warnings({"r": {"groups": ["internal"]}})
        assert len(warnings) == 1
        assert "internal" in warnings[0]
        assert "secret_scanning_push_protection" in warnings[0]

    def test_default_visibility_is_private(self):
        warnings = self._warnings({"r": {"groups": ["plain"], "secret_scanning": True}})
        assert len(warnings) == 1

    def test_repository_key_overrides_group(self):
        repos = {"r": {"groups": ["private"], "secret_scanning": False}}
        assert self._warnings(repos) == []

    def test_repository_visibility_overrides_group(self):
        repos = {"r": {"groups": ["private"], "visibility": "public"}}
        assert self._warnings(repos) == []

    def test_unset_and_disabled_do_not_warn(self):
        repos = {
            "unset": {"groups": ["plain"]},
            "off": {"groups": ["plain"], "secret_scanning": False},
        }
        assert self._warnings(repos) == []

    def test_later_group_wins(self):
        repos = {"r": {"groups": ["private", "public"]}}
        assert self._warnings(repos) == []
