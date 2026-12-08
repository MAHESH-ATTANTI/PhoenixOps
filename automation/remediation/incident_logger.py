
"""Structured JSON incident logging for PhoenixOps."""

import json
import os
import time
import uuid

from datetime import datetime, timezone
from pathlib import Path
from contextlib import contextmanager

from .config import Config


if os.name == "nt":
    import msvcrt
else:
    import fcntl


class IncidentLogError(Exception):
    """Raised when incident logging fails."""


class IncidentLogger:

    VALID_LEVELS = {
        "INFO",
        "WARNING",
        "ERROR",
        "CRITICAL",
    }

    def __init__(
        self,
        config: Config,
        log_path=None,
    ):

        self.project = config.get("project")
        self.environment = config.get("environment")

        self.log_path = Path(
            log_path
            if log_path is not None
            else config.get("paths", "incident_log")
        )

        self.log_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        self.lock_path = self.log_path.with_suffix(
            ".lock"
        )

    @staticmethod
    def new_incident_id() -> str:

        return str(uuid.uuid4())

    @contextmanager
    def _log_lock(self):

        with self.lock_path.open("a+b") as file:

            acquired = False
            deadline = time.monotonic() + 5

            if os.name == "nt":

                file.seek(0, os.SEEK_END)

                if file.tell() == 0:
                    file.write(b"\0")
                    file.flush()

            try:

                while not acquired:

                    try:

                        if os.name == "nt":

                            file.seek(0)

                            msvcrt.locking(
                                file.fileno(),
                                msvcrt.LK_NBLCK,
                                1,
                            )

                        else:

                            fcntl.flock(
                                file.fileno(),
                                fcntl.LOCK_EX
                                | fcntl.LOCK_NB,
                            )

                        acquired = True

                    except OSError as exc:

                        if time.monotonic() >= deadline:

                            raise IncidentLogError(
                                "Incident log lock timeout"
                            ) from exc

                        time.sleep(0.05)

                yield

            finally:

                if acquired:

                    if os.name == "nt":

                        file.seek(0)

                        msvcrt.locking(
                            file.fileno(),
                            msvcrt.LK_UNLCK,
                            1,
                        )

                    else:

                        fcntl.flock(
                            file.fileno(),
                            fcntl.LOCK_UN,
                        )

    def log(
        self,
        incident_id: str,
        hostname: str,
        event: str,
        message: str,
        level: str = "INFO",
        service=None,
        failure_type=None,
        details=None,
    ) -> dict:

        if level not in self.VALID_LEVELS:

            raise IncidentLogError(
                f"Invalid log level: {level}"
            )

        if not incident_id or not hostname or not event:

            raise IncidentLogError(
                "Missing required incident fields"
            )

        if details is not None and not isinstance(
            details, dict
        ):

            raise IncidentLogError(
                "Incident details must be a dictionary"
            )

        record = {
            "schema_version": 1,
            "timestamp": datetime.now(
                timezone.utc
            ).isoformat().replace("+00:00", "Z"),
            "project": self.project,
            "environment": self.environment,
            "incident_id": incident_id,
            "hostname": hostname,
            "service": service,
            "failure_type": failure_type,
            "event": event,
            "level": level,
            "message": message,
            "details": (
                details if details is not None else {}
            ),
        }

        try:

            line = json.dumps(
                record,
                ensure_ascii=False,
                allow_nan=False,
                separators=(",", ":"),
            )

            with self._log_lock():

                with self.log_path.open(
                    "a",
                    encoding="utf-8",
                ) as file:

                    file.write(line + "\n")
                    file.flush()

                    os.fsync(file.fileno())

        except (OSError, ValueError, TypeError) as exc:

            raise IncidentLogError(
                f"Unable to write incident log: {exc}"
            ) from exc

        return record
