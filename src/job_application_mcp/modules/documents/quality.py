"""Checks before saving extracted document content."""

from pathlib import Path


def require_extracted_text(text: str, filename: str) -> None:
    """Prevent empty or image-only PDFs from replacing usable Markdown."""
    if not text.strip():
        raise ValueError(
            f"Keine auslesbaren Texte in {filename}. "
            "Bitte ein textbasiertes PDF verwenden oder vorher OCR durchführen."
        )


def check_output_paths(paths: list[Path], *, overwrite: bool) -> None:
    """Check all destinations before a batch import writes any files."""
    existing = [path.as_posix() for path in paths if path.exists()]
    if existing and not overwrite:
        raise FileExistsError(
            "Ausgabedateien existieren bereits: " + ", ".join(existing)
            + ". Zum Ersetzen overwrite=true angeben."
        )


def write_markdown(path: Path, content: str, *, overwrite: bool) -> None:
    """Create Markdown without replacing an existing file unless requested."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w" if overwrite else "x", encoding="utf-8") as output:
        output.write(content)
