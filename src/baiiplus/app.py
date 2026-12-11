"""Application entry point for the BA II Plus calculator."""

from __future__ import annotations

import sys


def main() -> int:
    """Launch the calculator application.

    Returns:
        int: process exit code (0 on success).
    """
    # Imported lazily so the pure-Python engine stays importable without Qt.
    from baiiplus.ui.main_window import run_app

    return run_app()


if __name__ == "__main__":
    sys.exit(main())
