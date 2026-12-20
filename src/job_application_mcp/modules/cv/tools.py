"""MCP tools for the prepared CV."""

from .build import render_cv


def build_cv_pdf() -> str:
    """Render the prepared CV Markdown to LaTeX and PDF with XeLaTeX."""
    tex_path, pdf_path = render_cv()
    return f"Generated LaTeX: {tex_path}\nGenerated PDF: {pdf_path}"
