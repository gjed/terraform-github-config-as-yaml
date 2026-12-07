"""Tests for secret scanning validation in validate-config.py.

Covers the org settings rule (#106): the secret scanning keys are not tier-gated, only
members_can_create_internal_repositories is, and advanced_security needs a license the module
cannot see.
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
