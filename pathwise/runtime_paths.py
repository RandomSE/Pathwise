"""Local session files: logs.json, the dashboard HTML path, and car diagnostics."""

from __future__ import annotations

from pathlib import Path

SESSION_LOG_NAME = "logs.json"
DASHBOARD_HTML_NAME = "logs_dashboard.html"
CAR_DIAGNOSTICS_NAME = "car_diagnostics.jsonl"


def writable_dir(
    *,
    frozen: bool | None = None,
    executable: str | Path | None = None,
    cwd: str | Path | None = None,
) -> Path:
    """Directory for a local run. Frozen exe folders are not used."""
    del frozen, executable
    return Path(cwd) if cwd is not None else Path.cwd()


def session_log_path(
    *,
    frozen: bool | None = None,
    executable: str | Path | None = None,
    cwd: str | Path | None = None,
) -> Path:
    return writable_dir(frozen=frozen, executable=executable, cwd=cwd) / SESSION_LOG_NAME


def car_diagnostics_path(
    *,
    frozen: bool | None = None,
    executable: str | Path | None = None,
    cwd: str | Path | None = None,
) -> Path:
    return writable_dir(frozen=frozen, executable=executable, cwd=cwd) / CAR_DIAGNOSTICS_NAME


def dashboard_hint_path(session_path: str | Path | None = None) -> Path:
    if session_path is None:
        session_path = session_log_path()
    path = Path(session_path)
    parent = path.parent
    if str(parent) in ("", "."):
        parent = Path.cwd()
    stem = path.stem or "logs"
    return parent / f"{stem}_dashboard.html"


def open_path_in_browser(path: str | Path) -> None:
    import webbrowser

    target = Path(path).expanduser()
    webbrowser.open(target.resolve().as_uri())
