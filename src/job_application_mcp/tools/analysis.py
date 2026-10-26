"""Deterministic utilities for Copilot-led profile analysis."""

from pathlib import Path

_INPUT_FILES = (
    Path("data/input/cv.md"),
    Path("data/input/job_description.md"),
    Path("data/input/linkedin_profile.md"),
)


def check_analysis_inputs() -> str:
    """Check that source Markdown files are ready for Copilot-led analysis.

    This utility does not analyze profile content or create analysis reports.
    """
    missing = [path.as_posix() for path in _INPUT_FILES if not path.is_file()]
    if missing:
        raise FileNotFoundError(
            "Für die Copilot-Analyse fehlen Eingabedateien: " + ", ".join(missing)
        )

    return (
        "Alle Quelldateien sind vorhanden. Copilot kann die semantische Analyse "
        "durchführen und die Berichte unter data/processed/analysis/ erstellen."
    )
