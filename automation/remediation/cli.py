
"""Command-line entry point for PhoenixOps remediation."""

import argparse
import json
import sys

from dataclasses import asdict

from botocore.config import Config as BotoConfig

from .config import Config
from .aws_client import AWSClient
from .discovery import InstanceDiscovery
from .classifier import FailureClassifier
from .policies import PolicyEngine
from .state import StateManager
from .incident_logger import IncidentLogger
from .verification import RecoveryVerifier
from .escalation import EscalationManager
from .engine import RemediationEngine
from .reconciliation import PendingReconciler


def is_linux():
    return sys.platform.startswith("linux")


def build_parser():

    parser = argparse.ArgumentParser(
        description="PhoenixOps automated remediation engine"
    )

    parser.add_argument("--host", required=True)

    parser.add_argument("--service")

    parser.add_argument(
        "--state",
        choices=[
            "OK",
            "WARNING",
            "CRITICAL",
            "UNKNOWN",
        ],
    )

    parser.add_argument(
        "--state-type",
        choices=["SOFT", "HARD"],
    )

    parser.add_argument("--config", default=None)

    parser.add_argument("--profile", default=None)

    mode = parser.add_mutually_exclusive_group()

    mode.add_argument(
        "--execute",
        action="store_true",
        help="Enable live remediation. Default is dry run.",
    )

    mode.add_argument(
        "--reconcile",
        action="store_true",
        help="Reconcile a pending SSM command.",
    )

    return parser


def build_engine(config, profile=None):

    aws = AWSClient(
        config,
        profile_name=profile,
    )

    discovery = InstanceDiscovery(config, aws)

    state = StateManager(config)

    logger = IncidentLogger(config)

    verifier = RecoveryVerifier(config)

    sns_client = None

    if (
        config.get("escalation", "enabled") is True
        and config.get("escalation", "sns_enabled") is True
    ):

        sns_client = aws.session.client(
            "sns",
            region_name=aws.region,
            config=BotoConfig(
                connect_timeout=5,
                read_timeout=10,
                retries={
                    "mode": "standard",
                    "total_max_attempts": 1,
                },
            ),
        )

    escalation = EscalationManager(
        config,
        logger,
        sns_client,
    )

    return RemediationEngine(
        config=config,
        aws_client=aws,
        discovery=discovery,
        state=state,
        logger=logger,
        verifier=verifier,
        escalation=escalation,
    )


def build_reconciler(config, profile=None):

    aws = AWSClient(
        config,
        profile_name=profile,
    )

    state = StateManager(config)

    logger = IncidentLogger(config)

    return PendingReconciler(
        aws,
        state,
        logger,
    )


def main(argv=None):

    parser = build_parser()

    args = parser.parse_args(argv)

    if args.reconcile:

        if any([
            args.service is not None,
            args.state is not None,
            args.state_type is not None,
        ]):

            parser.error(
                "--reconcile requires only the host "
                "and optional configuration arguments"
            )

    elif not all([
        args.service,
        args.state,
        args.state_type,
    ]):

        parser.error(
            "--service, --state and --state-type "
            "are required for remediation events"
        )

    try:

        config = Config(args.config)

        if args.execute or args.reconcile:

            if not is_linux():

                print(
                    "Live operations require the Linux "
                    "Control Server.",
                    file=sys.stderr,
                )

                return 2

        if args.reconcile:

            allowed_hosts = config.get(
                "discovery",
                "allowed_hosts",
            )

            if args.host not in allowed_hosts:

                print(
                    "Unauthorized reconciliation host",
                    file=sys.stderr,
                )

                return 2

            reconciler = build_reconciler(
                config,
                args.profile,
            )

            result = reconciler.reconcile(args.host)

            output = {
                "mode": "RECONCILE",
                "hostname": args.host,
                **asdict(result),
            }

            print(json.dumps(output, indent=2))

            if result.resolved:
                return 0

            if result.status == "NOT_PENDING":
                return 0

            return 1

        if not args.execute:

            classifier = FailureClassifier(config)

            policy = PolicyEngine(config)

            classification = classifier.classify(
                args.host,
                args.service,
                args.state,
                args.state_type,
            )

            decision = policy.evaluate(
                classification
            )

            output = {
                "mode": "DRY_RUN",
                "hostname": args.host,
                "service": args.service,
                "state": args.state,
                "state_type": args.state_type,
                "failure_type": (
                    classification.failure_type.value
                ),
                "action": decision.action.value,
                "reason": decision.reason,
                "max_attempts": decision.max_attempts,
                "cooldown_seconds": (
                    decision.cooldown_seconds
                ),
            }

            print(json.dumps(output, indent=2))

            return 0

        engine = build_engine(
            config,
            args.profile,
        )

        result = engine.process(
            args.host,
            args.service,
            args.state,
            args.state_type,
        )

        output = {
            "mode": "LIVE",
            "hostname": args.host,
            "service": args.service,
            **asdict(result),
        }

        print(json.dumps(output, indent=2))

        return 0 if result.success else 1

    except Exception as exc:

        print(
            json.dumps({
                "status": "ERROR",
                "error_type": type(exc).__name__,
                "message": "PhoenixOps CLI execution failed",
            }),
            file=sys.stderr,
        )

        return 1


if __name__ == "__main__":

    sys.exit(main())
