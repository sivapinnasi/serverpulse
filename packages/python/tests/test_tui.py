"""Tests for interactive terminal dashboard rendering."""

from serverpulse import ServerPulse
from serverpulse.tui import render_dashboard_frame


def test_dashboard_frames_render_cleanly() -> None:
    monitor = ServerPulse()
    for idx in range(5):
        frame = render_dashboard_frame(monitor, view_index=idx, no_color=True)
        assert "ServerPulse" in frame
        assert "CPU:" in frame
        assert "RAM:" in frame
