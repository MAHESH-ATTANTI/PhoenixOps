import os
from contextlib import contextmanager
from pathlib import Path

from automation.chaos.safety import ChaosSafetyError


class ExperimentLock:
    def __init__(self, directory):
        self.directory = Path(directory)
        self.path = self.directory / "experiment.lock"

    @contextmanager
    def acquire(self):
        self.directory.mkdir(
            parents=True,
            exist_ok=True,
        )

        try:
            descriptor = os.open(
                self.path,
                os.O_CREAT | os.O_EXCL | os.O_WRONLY,
                0o600,
            )

        except FileExistsError as error:
            raise ChaosSafetyError(
                "Another experiment is active or "
                "requires manual reconciliation"
            ) from error

        try:
            with os.fdopen(descriptor, "w") as file:
                file.write(f"pid={os.getpid()}\n")
                file.flush()
                os.fsync(file.fileno())

            yield

        except BaseException:
            # Preserve the lock if execution is interrupted.
            raise

        else:
            self.path.unlink()