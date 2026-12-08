
"""Centralized configuration loader for PhoenixOps."""

import json
from pathlib import Path
from typing import Any, Optional


DEFAULT_CONFIG_PATH = (
    Path(__file__).resolve().parents[1]
    / "config"
    / "remediation.json"
)


class ConfigurationError(Exception):
    """Raised when remediation configuration is invalid."""


class Config:
    """Load and validate remediation configuration."""

    REQUIRED_SECTIONS = (
        "project",
        "environment",
        "aws",
        "discovery",
        "remediation",
        "verification",
        "paths",
        "escalation",
    )

    def __init__(self, config_path=None):
        self.path = (
            Path(config_path)
            if config_path is not None
            else DEFAULT_CONFIG_PATH
        )

        self.data = self._load()
        self._validate()

    def _load(self) -> dict:
        try:
            with self.path.open(
                "r", encoding="utf-8"
            ) as file:
                return json.load(file)

        except FileNotFoundError as exc:
            raise ConfigurationError(
                f"Configuration file not found: {self.path}"
            ) from exc

        except (OSError, json.JSONDecodeError) as exc:
            raise ConfigurationError(
                f"Unable to load configuration: {exc}"
            ) from exc

    def get(
        self,
        section: str,
        key: Optional[str] = None,
    ) -> Any:

        if section not in self.data:
            raise ConfigurationError(
                f"Unknown configuration section: {section}"
            )

        section_value = self.data[section]

        if key is None:
            return section_value

        if not isinstance(section_value, dict):
            raise ConfigurationError(
                f"Section is not a dictionary: {section}"
            )

        if key not in section_value:
            raise ConfigurationError(
                f"Missing configuration key: {section}.{key}"
            )

        return section_value[key]

    def _validate(self) -> None:

        if not isinstance(self.data, dict):
            raise ConfigurationError(
                "Configuration must be a JSON object"
            )

        # Validate required sections
        for section in self.REQUIRED_SECTIONS:
            if section not in self.data:
                raise ConfigurationError(
                    f"Missing configuration section: {section}"
                )

        # Validate dictionary sections
        for section in self.REQUIRED_SECTIONS[2:]:
            if not isinstance(self.data[section], dict):
                raise ConfigurationError(
                    f"Invalid configuration section: {section}"
                )

        # Validate positive integer settings
        positive_integer_fields = (
            ("aws", "command_timeout"),
            ("aws", "execution_timeout"),
            ("aws", "poll_interval"),
            ("remediation", "cooldown_seconds"),
            ("remediation", "max_attempts"),
            ("remediation", "initial_backoff_seconds"),
            ("remediation", "backoff_multiplier"),
            ("remediation", "max_backoff_seconds"),
            ("verification", "timeout_seconds"),
            ("verification", "max_attempts"),
            ("verification", "retry_interval_seconds"),
        )

        for section, key in positive_integer_fields:
            value = self.get(section, key)

            if type(value) is not int or value <= 0:
                raise ConfigurationError(
                    f"{section}.{key} must be a positive integer; "
                    f"received {value!r} ({type(value).__name__})"
                )

        # Validate AWS region
        if self.get("aws", "region") != "ap-southeast-2":
            raise ConfigurationError(
                "Unexpected AWS region"
            )

        # Validate approved SSM document
        if self.get("aws", "ssm_document") != (
            "PhoenixOps-PuppetRemediation"
        ):
            raise ConfigurationError(
                "Unauthorized SSM remediation document"
            )

        # Validate remediation trigger
        if (
            self.get("remediation", "trigger_state") != "CRITICAL"
            or self.get(
                "remediation", "trigger_state_type"
            ) != "HARD"
        ):
            raise ConfigurationError(
                "Remediation requires HARD CRITICAL"
            )

        # Validate allowed hosts
        hosts = self.get("discovery", "allowed_hosts")

        if (
            not isinstance(hosts, list)
            or not hosts
            or not all(
                isinstance(host, str) and host
                for host in hosts
            )
        ):
            raise ConfigurationError(
                "Allowed hosts must be a non-empty list of names"
            )
