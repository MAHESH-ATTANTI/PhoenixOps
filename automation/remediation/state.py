
"""Persistent remediation state and host locking."""

import json
import os
import time
import errno
import tempfile

from contextlib import contextmanager
from pathlib import Path

from .config import Config


if os.name == "nt":
    import msvcrt
else:
    import fcntl


class StateError(Exception):
    """Raised when remediation state cannot be managed."""


class StateManager:

    def __init__(
        self,
        config: Config,
        state_directory=None,
        lock_directory=None,
        clock=time.time,
    ):

        self.allowed_hosts = config.get(
            "discovery", "allowed_hosts"
        )

        self.cooldown_seconds = config.get(
            "remediation", "cooldown_seconds"
        )

        self.state_directory = Path(
            state_directory
            if state_directory is not None
            else config.get("paths", "state_directory")
        )

        self.lock_directory = Path(
            lock_directory
            if lock_directory is not None
            else config.get("paths", "lock_directory")
        )

        self.clock = clock

        self.state_directory.mkdir(
            parents=True, exist_ok=True
        )

        self.lock_directory.mkdir(
            parents=True, exist_ok=True
        )

    def _validate_host(self, hostname):

        if hostname not in self.allowed_hosts:
            raise StateError(
                f"Unauthorized host: {hostname}"
            )

    def _state_path(self, hostname):

        self._validate_host(hostname)

        return self.state_directory / (
            f"{hostname}.json"
        )

    @contextmanager
    def host_lock(self, hostname):

        self._validate_host(hostname)

        lock_path = self.lock_directory / (
            f"{hostname}.lock"
        )

        acquired = False

        with lock_path.open("a+b") as file:

            try:
                if os.name == "nt":

                    file.seek(0, os.SEEK_END)

                    if file.tell() == 0:
                        file.write(b"\0")
                        file.flush()

                    file.seek(0)

                    msvcrt.locking(
                        file.fileno(),
                        msvcrt.LK_NBLCK,
                        1,
                    )

                else:

                    fcntl.flock(
                        file.fileno(),
                        fcntl.LOCK_EX | fcntl.LOCK_NB,
                    )

                acquired = True

            except OSError as exc:

                if exc.errno not in (
                    errno.EACCES,
                    errno.EAGAIN,
                    errno.EDEADLK,
                ):
                    raise StateError(
                        f"Unable to acquire host lock: {exc}"
                    ) from exc

            try:

                yield acquired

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

    def read_state(self, hostname):

        path = self._state_path(hostname)

        try:

            with path.open(
                "r", encoding="utf-8"
            ) as file:

                state = json.load(file)

        except FileNotFoundError:

            return {}

        except (OSError, json.JSONDecodeError) as exc:

            raise StateError(
                f"Unable to read host state: {exc}"
            ) from exc

        if not isinstance(state, dict):

            raise StateError(
                f"Invalid state for {hostname}"
            )

        if state.get("hostname") != hostname:

            raise StateError(
                "State hostname mismatch"
            )

        if state.get("status") not in {
            "pending",
            "success",
            "failed",
        }:

            raise StateError(
                "Invalid remediation status"
            )

        timestamp = state.get("last_attempt")

        if (
            type(timestamp) not in (int, float)
            or not 0 <= timestamp < float("inf")
        ):

            raise StateError(
                "Invalid remediation timestamp"
            )

        return state

    def write_state(self, hostname, state):

        path = self._state_path(hostname)

        temporary_path = None

        try:

            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=self.state_directory,
                delete=False,
            ) as file:

                temporary_path = Path(file.name)

                json.dump(
                    state,
                    file,
                    indent=2,
                    allow_nan=False,
                )

                file.flush()
                os.fsync(file.fileno())

            os.replace(temporary_path, path)

        except (OSError, ValueError, TypeError) as exc:

            raise StateError(
                f"Unable to persist host state: {exc}"
            ) from exc

        finally:

            if (
                temporary_path is not None
                and temporary_path.exists()
            ):

                temporary_path.unlink()

    def cooldown_remaining(self, hostname):

        state = self.read_state(hostname)

        if not state:
            return 0

        elapsed = max(
            0,
            self.clock() - state["last_attempt"],
        )

        return max(
            0,
            self.cooldown_seconds - elapsed,
        )

    def can_remediate(self, hostname):

        state = self.read_state(hostname)

        if state.get("status") == "pending":

            return (
                False,
                "Previous execution remains unconfirmed",
            )

        remaining = self.cooldown_remaining(
            hostname
        )

        if remaining > 0:

            return (
                False,
                f"Cooldown active: {remaining:.0f}s remaining",
            )

        return True, "Remediation permitted"

    def mark_started(self, hostname):

        allowed, reason = self.can_remediate(
            hostname
        )

        if not allowed:
            raise StateError(reason)

        self.write_state(
            hostname,
            {
                "hostname": hostname,
                "last_attempt": self.clock(),
                "status": "pending",
                "command_id": None,
            },
        )

    def mark_dispatched(self, hostname, command_id):

        state = self.read_state(hostname)

        if state.get("status") != "pending":

            raise StateError(
                "No pending remediation"
            )

        state["command_id"] = command_id

        self.write_state(hostname, state)

    def mark_finished(self, hostname, success):

        state = self.read_state(hostname)

        if state.get("status") != "pending":

            raise StateError(
                "No pending remediation"
            )

        state["status"] = (
            "success" if success else "failed"
        )

        state["finished_at"] = self.clock()

        self.write_state(hostname, state)
