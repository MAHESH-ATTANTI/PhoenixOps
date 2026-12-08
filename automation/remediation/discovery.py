
"""Dynamic EC2 instance discovery for PhoenixOps."""

from botocore.exceptions import BotoCoreError, ClientError

from .config import Config
from .aws_client import AWSClient


class DiscoveryError(Exception):
    """Raised when instance discovery fails."""


class InstanceDiscovery:

    def __init__(
        self,
        config: Config,
        aws_client: AWSClient,
    ):
        self.config = config
        self.aws_client = aws_client

        self.required_tags = config.get(
            "discovery", "required_tags"
        )

        self.allowed_hosts = config.get(
            "discovery", "allowed_hosts"
        )

    def discover_instances(self) -> list:

        filters = [
            {
                "Name": "instance-state-name",
                "Values": ["running"],
            }
        ]

        for key, value in self.required_tags.items():
            filters.append(
                {
                    "Name": f"tag:{key}",
                    "Values": [value],
                }
            )

        instances = []

        try:
            paginator = (
                self.aws_client.ec2.get_paginator(
                    "describe_instances"
                )
            )

            for page in paginator.paginate(
                Filters=filters
            ):
                for reservation in page.get(
                    "Reservations", []
                ):
                    for instance in reservation.get(
                        "Instances", []
                    ):
                        tags = {
                            tag["Key"]: tag["Value"]
                            for tag in instance.get(
                                "Tags", []
                            )
                        }

                        instances.append(
                            {
                                "instance_id": instance[
                                    "InstanceId"
                                ],
                                "name": tags.get("Name", ""),
                                "private_ip": instance.get(
                                    "PrivateIpAddress"
                                ),
                                "state": instance[
                                    "State"
                                ]["Name"],
                                "tags": tags,
                            }
                        )

        except (ClientError, BotoCoreError) as exc:
            raise DiscoveryError(
                f"EC2 discovery failed: {exc}"
            ) from exc

        return instances

    def resolve_host(self, hostname: str) -> dict:

        if hostname not in self.allowed_hosts:
            raise DiscoveryError(
                f"Unauthorized host: {hostname}"
            )

        environment = self.config.get("environment")

        prefix = (
            f"{self.config.get('project').lower()}-"
        )

        if not hostname.startswith(prefix):
            raise DiscoveryError(
                f"Invalid hostname: {hostname}"
            )

        suffix = hostname[len(prefix):]

        expected_name = (
            f"{prefix}{environment}-{suffix}"
        )

        matches = [
            instance
            for instance in self.discover_instances()
            if instance["name"] == expected_name
        ]

        if not matches:
            raise DiscoveryError(
                f"No running instance found for {hostname}"
            )

        if len(matches) != 1:
            raise DiscoveryError(
                f"Multiple instances found for {hostname}"
            )

        instance = matches[0]

        if not instance["private_ip"]:
            raise DiscoveryError(
                f"No private IP found for {hostname}"
            )

        return {
            "hostname": hostname,
            **instance,
        }
