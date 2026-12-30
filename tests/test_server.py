"""Check the MCP surface and the CV tool adapter."""

import asyncio

from job_application_mcp import server
from job_application_mcp.modules.cv import tools
from job_application_mcp.modules.cv import build


def test_server_exposes_three_modules_tools():
    registered = asyncio.run(server.mcp.list_tools())
    assert {tool.name for tool in registered} == {
        "read_job_url",
        "research_company",
        "parse_cv",
        "save_cv_markdown",
        "save_linkedin_markdown",
        "prepare_linkedin_review",
        "save_linkedin_recommendations",
        "build_cv_pdf",
        "check_cv_layout",
        "fit_cv_layout",
    }


def test_cv_tool_returns_build_paths(tmp_path, monkeypatch):
    tex = tmp_path / "cv.tex"
    pdf = tmp_path / "cv.pdf"
    monkeypatch.setattr(tools, "render_cv", lambda: (tex, pdf))
    assert tools.build_cv_pdf() == f"Generated LaTeX: {tex}\nGenerated PDF: {pdf}"


def test_render_cv_without_compilation_uses_configured_paths(tmp_path, monkeypatch):
    source = tmp_path / "source.md"
    template = tmp_path / "main.tex"
    tex = tmp_path / "output" / "cv.tex"
    source.write_text("# Example Candidate\n\n## Profile\nExample text.\n", encoding="utf-8")
    template.write_text("{{CV_TITLE}}\n{{CV_CONTENT}}", encoding="utf-8")
    monkeypatch.setattr(build, "SOURCE", source)
    monkeypatch.setattr(build, "TEMPLATE", template)
    monkeypatch.setattr(build, "OUTPUT_TEX", tex)

    assert build.render_cv(compile_pdf=False) == (tex, None)
    assert "Example Candidate" in tex.read_text(encoding="utf-8")
