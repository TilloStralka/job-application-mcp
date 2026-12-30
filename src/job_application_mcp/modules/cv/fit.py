"""Bounded deterministic layout optimisation; the LLM owns content decisions."""
from __future__ import annotations

import hashlib
from pathlib import Path
import re
import tempfile

from . import build
from .layout import inspect_layout

MAX_ATTEMPTS = 3
REVIEW_GAP_RATIO = 0.15
STACKED_MIN_GAP_RATIO = 0.025


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _rank(report: dict, skill_layout: str = "inline") -> tuple:
    pages = report["pages"]
    return (
        not report["technical_pass"],
        abs(report["page_count"] - report["target_pages"]),
        len(report["issues"]),
        report["max_overfull_pt"],
        sum(not warning.startswith("underfilled_page_") for warning in report["warnings"]),
        round(pages[0]["bottom_gap_ratio"], 2) if pages else 1.0,
        skill_layout != "stacked",
        len(report["warnings"]),
        max((page["bottom_gap_ratio"] for page in pages[:-1]), default=0.0),
        sum(page["bottom_gap_ratio"] for page in pages),
    )


def _compact_reason(report: dict) -> bool:
    return (
        report["page_count"] > report["target_pages"]
        or "latex_overfull_box" in report["issues"]
        or "cv_block_exceeds_page" in report["issues"]
    )


def _compact_report(report: dict) -> dict:
    return {**report, "pages": [{k: v for k, v in page.items() if k != "text_blocks"}
                                 for page in report["pages"]]}


def fit_cv_layout(target_pages: int = 2, variant: bool = False,
                  max_attempts: int = MAX_ATTEMPTS,
                  skill_layout: str = "auto") -> dict:
    """Try up to three layout-only profiles; never rewrite CV Markdown.

    Publish the best technically passing candidate only. If none pass, keep
    existing outputs and return measurements so the client can triage content.
    A pass is not approval of the visual design.
    """
    if target_pages not in (1, 2):
        raise ValueError("target_pages must be 1 or 2")
    if not 1 <= max_attempts <= MAX_ATTEMPTS:
        raise ValueError(f"max_attempts must be between 1 and {MAX_ATTEMPTS}")
    if skill_layout not in ("auto", "inline", "stacked"):
        raise ValueError("skill_layout must be auto, inline or stacked")
    variant_pages = target_pages if variant else None
    source, output_tex, output_pdf = build.cv_paths(variant_pages)
    if build._has_symlink(source) or not source.is_file():
        raise build.BuildError("Prepared CV Markdown is missing or symlinked.")
    initial_digest = _digest(source)
    has_skill_categories = bool(re.search(
        r"(?m)^##\s+(?:Core Skills|Kernkompetenzen)\s*$", source.read_text(encoding="utf-8")
    ))
    for path in (output_tex, output_pdf, output_tex.parent / "cv_photo_render.jpg"):
        build._safe_destination(path)
    output_tex.parent.mkdir(parents=True, exist_ok=True)

    attempts = []
    best = None
    initial_first_gap = None
    initial_layout = "inline" if skill_layout == "auto" else skill_layout
    candidates = [(p, initial_layout) for p in ("balanced", "compact", "airy")]
    with tempfile.TemporaryDirectory(prefix="cv-fit-", dir=output_tex.parent) as temp:
        for index in range(max_attempts):
            if _digest(source) != initial_digest:
                raise build.BuildError("CV Markdown changed during fitting; no output published.")
            profile, candidate_layout = candidates[index]
            candidate = Path(temp) / f"{index}-{profile}-{candidate_layout}"
            candidate.mkdir()
            logs: list[str] = []
            photo: list[dict] = []
            try:
                tex, pdf = build.render_cv(
                    diagnostics=logs, variant_pages=variant_pages, layout_profile=profile,
                    candidate_dir=candidate, photo_diagnostics=photo,
                    skill_layout=candidate_layout,
                )
                if pdf is None:
                    raise build.BuildError("CV renderer did not generate a PDF.")
                report = inspect_layout(pdf, logs[0], target_pages)
            except build.BuildError as error:
                # Compiler errors can include CV content; do not send raw logs
                # between intermediate checks or silently replace output.
                issue = (
                    "cv_block_exceeds_page"
                    if "CVLAYOUT_OVERSIZED_BLOCK" in str(error)
                    or "CV block exceeds one page" in str(error)
                    else "render_failed"
                )
                attempts.append({"profile": profile, "skill_layout": candidate_layout, "technical_pass": False,
                                 "issues": [issue]})
                continue
            test_stacked = False
            if index == 0:
                profiles = ["compact", "airy"] if _compact_reason(report) else ["airy", "compact"]
                candidates[1:] = [(p, initial_layout) for p in profiles]
                first_gap = report["pages"][0]["bottom_gap_ratio"] if report["pages"] else 0
                initial_first_gap = first_gap
                test_stacked = (
                    skill_layout == "auto" and has_skill_categories
                    and report["technical_pass"] and first_gap >= STACKED_MIN_GAP_RATIO
                )
                if test_stacked:
                    candidates[1:] = [("balanced", "stacked"), ("compact", "stacked")]
            elif index == 1 and candidate_layout == "stacked" and report["technical_pass"]:
                if (not report["warnings"] and report["pages"]
                        and report["pages"][0]["bottom_gap_ratio"] <= REVIEW_GAP_RATIO
                        and report["pages"][0]["bottom_gap_ratio"] <= initial_first_gap):
                    candidates[2] = ("airy", "stacked")
            attempts.append({
                "profile": profile, "skill_layout": candidate_layout, "page_count": report["page_count"],
                "technical_pass": report["technical_pass"], "issues": report["issues"],
                "warnings": report["warnings"],
                "bottom_gap_ratios": [page["bottom_gap_ratio"] for page in report["pages"]],
            })
            if best is None or _rank(report, candidate_layout) < _rank(best[0], best[5]):
                best = (report, profile, tex, pdf, photo[0] if photo else {}, candidate_layout)
            if (
                not test_stacked and report["technical_pass"] and not report["warnings"]
                and not (index == 1 and candidate_layout == "stacked" and best[5] != "stacked")
                and all(p["bottom_gap_ratio"] <= REVIEW_GAP_RATIO for p in report["pages"])
            ):
                break
        if _digest(source) != initial_digest:
            raise build.BuildError("CV Markdown changed during fitting; no output published.")

        result = {
            "target_pages": target_pages, "attempt_count": len(attempts), "attempts": attempts,
            "content_unchanged": True, "visual_review_required": True, "published": False,
            "selected_profile": best[1] if best else None,
            "selected_skill_layout": best[5] if best else None,
            "first_page_bottom_gap_ratio": best[0]["pages"][0]["bottom_gap_ratio"] if best and best[0]["pages"] else None,
            "report": _compact_report(best[0]) if best else None,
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
