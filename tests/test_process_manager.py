"""Tests for process manager tracking and termination."""

from unittest.mock import MagicMock
from services.process_manager import ProcessManager


def test_process_manager_register_and_terminate():
    pm = ProcessManager()
    mock_proc = MagicMock()
    mock_proc.pid = 9999
    mock_proc.poll.return_value = None  # running

    pm.register("test_proc", mock_proc)
    assert pm.is_running("test_proc") is True

    pm.terminate("test_proc")
    mock_proc.terminate.assert_called_once()
    assert pm.is_running("test_proc") is False


def test_process_manager_cleanup_all():
    pm = ProcessManager()
    mock_proc1 = MagicMock()
    mock_proc1.poll.return_value = None
    mock_proc2 = MagicMock()
    mock_proc2.poll.return_value = None

    pm.register("proc1", mock_proc1)
    pm.register("proc2", mock_proc2)

    pm.cleanup_all()
    mock_proc1.terminate.assert_called_once()
    mock_proc2.terminate.assert_called_once()
