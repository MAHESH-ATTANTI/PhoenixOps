import argparse
import json
import platform
import select
import sys

from automation.chaos.controller import ExperimentController


OPERATOR_TIMEOUT_SECONDS = 60


def operator_injection():
    print("\nPREFLIGHT PASSED — EXPERIMENT LOCK ACQUIRED")
    print("Execute the approved fault command on Web-1 only.")
    print("Submit the fault timestamp within 60 seconds.")
    print("FAULT_INJECTED_AT: ", end="", flush=True)

    readable, _, _ = select.select(
        [sys.stdin],
        [],
        [],
        OPERATOR_TIMEOUT_SECONDS,
    )

    if not readable:
        raise TimeoutError(
            "Operator input timeout. Verify target health "
            "and reconcile the experiment lock before retrying."
        )

    timestamp = sys.stdin.readline().strip()

    if not timestamp:
        raise ValueError(
            "Fault injection timestamp is required"
        )

    return timestamp


def main():
    parser = argparse.ArgumentParser(
        description="PhoenixOps Chaos Experiment Controller"
    )

    parser.add_argument(
        "--host",
        required=True,
    )

    parser.add_argument(
        "--scenario",
        required=True,
        choices=[
            "nginx_stop",
            "nginx_package_removal",
            "website_file_deletion",
            "website_content_drift",
        ],
    )

    parser.add_argument(
        "--confirm",
        action="store_true",
    )

    args = parser.parse_args()

    if platform.system() != "Linux":
        print(
            "Live chaos experiments require Linux.",
            file=sys.stderr,
        )
        return 2

    if not args.confirm:
        print(
            "Explicit confirmation is required.",
            file=sys.stderr,
        )
        return 2

    try:
        controller = ExperimentController()

        result = controller.run(
            hostname=args.host,
            scenario=args.scenario,
            confirmed=args.confirm,
            inject_fault=operator_injection,
        )

        print(json.dumps(result, indent=4))

        return 0

    except KeyboardInterrupt:
        print(
            "\nExperiment interrupted. Manual reconciliation required.",
            file=sys.stderr,
        )
        return 130

    except Exception as error:
        print(
            f"ERROR: {error}",
            file=sys.stderr,
        )
        return 1


if __name__ == "__main__":
    sys.exit(main())