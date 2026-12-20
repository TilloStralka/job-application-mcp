#!/usr/bin/env python3
"""Build the prepared CV using the shared CV module."""

import sys
from pathlib import Path

# Support running directly from a checkout without an editable installation.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from job_application_mcp.modules.cv.build import main


if __name__ == "__main__":
    raise SystemExit(main())
