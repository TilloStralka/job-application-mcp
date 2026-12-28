"""Bounded deterministic layout optimisation; the LLM owns content decisions."""
from __future__ import annotations

import hashlib
from pathlib import Path
import tempfile

from . import build
from .layout import inspect_layout

MAX_ATTEMPTS = 3


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _rank(report: dict) -> tuple:
    pages = report["pages"]
    return (
        not report["technical_pass"],
        abs(report["page_count"] - report["target_pages"]),
        len(report["issues"]),
        report["max_overfull_pt"],
        len(report["warnings"]),
        sum(page["bottom_gap_ratio"] for page in pages),
    )


def _compact_reason(report: dict) -> bool:
    return (
        report["page_count"] > report["target_pages"]
        or "latex_overfull_box" in report["issues"]
        or "cv_block_exceeds_page" in report["issues"]
    )


def fit_cv_layout(target_pages: int = 2, variant: bool = False,
                  max_attempts: int = MAX_ATTEMPTS) -> dict:
    """Try up to three layout-only profiles; never rewrite CV Markdown.

    Publish the best technically passing candidate only. If none pass, keep
    existing outputs and return measurements so the client can triage content.
    A pass is not approval of the visual design.
    """
    if target_pages not in (1, 2):
        raise ValueError("target_pages must be 1 or 2")
    if not 1 <= max_attempts <= MAX_ATTEMPTS:
        raise ValueError(f"max_attempts must be between 1 and {MAX_ATTEMPTS}")
    variant_pages = target_pages if variant else None
    source, output_tex, output_pdf = build.cv_paths(variant_pages)
    if build._has_symlink(source) or not source.is_file():
        raise build.BuildError("Prepared CV Markdown is missing or symlinked.")
    initial_digest = _digest(source)
    for path in (output_tex, output_pdf, output_tex.parent / "cv_photo_render.jpg"):
        build._safe_destination(path)
    output_tex.parent.mkdir(parents=True, exist_ok=True)

    attempts = []
    best = None
    profiles = ["balanced", "compact", "airy"]
    with tempfile.TemporaryDirectory(prefix="cv-fit-", dir=output_tex.parent) as temp:
        for index in range(max_attempts):
            if _digest(source) != initial_digest:
                raise build.BuildError("CV Markdown changed during fitting; no output published.")
            profile = profiles[index]
            candidate = Path(temp) / profile
            candidate.mkdir()
            logs: list[str] = []
            photo: list[dict] = []
            try:
                tex, pdf = build.render_cv(
                    diagnostics=logs, variant_pages=variant_pages, layout_profile=profile,
                    candidate_dir=candidate, photo_diagnostics=photo,
                )
                if pdf is None:
                    raise build.BuildError("CV renderer did not generate a PDF.")
                report = inspect_layout(pdf, logs[0], target_pages)
            except build.BuildError:
                # Compiler errors can include CV content; do not send raw logs
                # between intermediate checks or silently replace output.
                attempts.append({"profile": profile, "technical_pass": False,
                                 "issues": ["render_failed"]})
                continue
            if index == 0:
                profiles[1:] = ["compact", "airy"] if _compact_reason(report) else ["airy", "compact"]
            attempts.append({
                "profile": profile, "page_count": report["page_count"],
                "technical_pass": report["technical_pass"], "issues": report["issues"],
                "warnings": report["warnings"],
                "bottom_gap_ratios": [page["bottom_gap_ratio"] for page in report["pages"]],
            })
            if best is None or _rank(report) < _rank(best[0]):
                best = (report, profile, tex, pdf, photo[0] if photo else {})
            if report["technical_pass"] and not report["warnings"]:
                break
        if _digest(source) != initial_digest:
            raise build.BuildError("CV Markdown changed during fitting; no output published.")

        result = {
            "target_pages": target_pages, "attempt_count": len(attempts), "attempts": attempts,
            "content_unchanged": True, "visual_review_required": True, "published": False,
            "selected_profile": best[1] if best else None,
            "report": best[0] if best else None,
            "photo": best[4] if best else None,
        }
        if best and best[0]["technical_pass"]:
            for candidate, destination in ((best[2], output_tex), (best[3], output_pdf)):
                build._safe_destination(destination)
                # Atomic rename on the same filesystem; no failed candidate
                # replaces a previous valid document.
                candidate.replace(destination)
            image = best[2].parent / "cv_photo_render.jpg"
            if image.is_file():
                image.replace(output_tex.parent / image.name)
            result.update(published=True, pdf_path=str(output_pdf),
                          next_action="visual_review")
        else:
            result["next_action"] = (
                "review_diagnostics_and_content_triage" if best else "repair_renderer"
            )
        return result
