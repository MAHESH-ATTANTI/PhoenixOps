import pytest

from automation.chaos.locking import ExperimentLock
from automation.chaos.safety import ChaosSafetyError


def test_lock_acquisition(tmp_path):
    lock = ExperimentLock(tmp_path)

    with lock.acquire():
        assert lock.path.exists()

    assert not lock.path.exists()


def test_concurrent_experiment_rejected(tmp_path):
    first = ExperimentLock(tmp_path)
    second = ExperimentLock(tmp_path)

    with first.acquire():
        with pytest.raises(ChaosSafetyError):
            with second.acquire():
                pass

    assert not first.path.exists()


def test_interrupted_experiment_preserves_lock(tmp_path):
    lock = ExperimentLock(tmp_path)

    with pytest.raises(RuntimeError):
        with lock.acquire():
            raise RuntimeError("Experiment interrupted")

    assert lock.path.exists()


def test_existing_lock_blocks_new_experiment(tmp_path):
    lock = ExperimentLock(tmp_path)

    lock.path.write_text(
        "pid=12345\n",
        encoding="utf-8",
    )

    with pytest.raises(ChaosSafetyError):
        with lock.acquire():
            pass

    assert lock.path.exists()