"""MCP tools for the prepared CV."""

from .build import render_cv
from .layout import inspect_layout
from .fit import fit_cv_layout


def build_cv_pdf() -> str:
    """Render the prepared CV Markdown to LaTeX and PDF with XeLaTeX."""
    tex_path, pdf_path = render_cv()
    return f"Generated LaTeX: {tex_path}\nGenerated PDF: {pdf_path}"


def check_cv_layout(target_pages: int = 2, variant: bool = False) -> dict:
    """Render and check the master CV or a separately prepared page variant."""
    if target_pages not in (1, 2):
        raise ValueError("target_pages must be 1 or 2")
    diagnostics: list[str] = []
    photo: list[dict] = []
    _, pdf_path = render_cv(
        diagnostics=diagnostics, variant_pages=target_pages if variant else None,
        layout_pages=target_pages,
        photo_diagnostics=photo,
    )
    if pdf_path is None:
        raise RuntimeError("The PDF was not generated.")
    report = inspect_layout(pdf_path, diagnostics[0], target_pages)
    if photo:
        report["photo"] = photo[0]
    report["pdf_path"] = str(pdf_path)
    return report
