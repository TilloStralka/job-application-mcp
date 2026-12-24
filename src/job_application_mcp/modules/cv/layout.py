"""Compact technical checks for the project's single-column PDF layout."""

from pathlib import Path
import re

import pymupdf

# Match geometry in templates/cv/cv_style.sty, in PDF points.
SIDE_MARGIN = 1.8 * 72 / 2.54
VERTICAL_MARGIN = 1.6 * 72 / 2.54
TOLERANCE = 3.0


def inspect_layout(pdf_path: Path, latex_log: str, target_pages: int) -> dict:
    """Report layout signals without returning CV text or page images."""
    if target_pages not in (1, 2):
        raise ValueError("target_pages must be 1 or 2")
    pages = []
    with pymupdf.open(pdf_path) as document:
        for page in document:
            bounds = page.rect
            outside = 0
            words = 0
            for word in page.get_text("words"):
                x0, y0, x1, y1, text = word[:5]
                # The template places the page number in the footer.
                if text == str(page.number + 1) and y0 > bounds.height - VERTICAL_MARGIN:
                    continue
                words += 1
                if (
                    x0 < SIDE_MARGIN - TOLERANCE
                    or x1 > bounds.width - SIDE_MARGIN + TOLERANCE
                    or y0 < VERTICAL_MARGIN - TOLERANCE
                    or y1 > bounds.height - VERTICAL_MARGIN + TOLERANCE
                ):
                    outside += 1
            pages.append({
                "page": page.number + 1,
                "word_count": words,
                "words_outside_content_bounds": outside,
            })

    overfull = re.findall(r"Overfull \\[hv]box(?:\s*\(([\d.]+)pt too (?:wide|high)\))?", latex_log)
    sizes = [float(size) for size in overfull if size]
    issues = []
    if len(pages) != target_pages:
        issues.append("page_count_mismatch")
    if overfull:
        issues.append("latex_overfull_box")
    if any(page["words_outside_content_bounds"] for page in pages):
        issues.append("text_outside_content_bounds")
    if any(not page["word_count"] for page in pages):
        issues.append("page_without_detectable_text")
    return {
        "target_pages": target_pages,
        "page_count": len(pages),
        "pages": pages,
        "overfull_boxes": len(overfull),
        "max_overfull_pt": max(sizes, default=0.0),
        "issues": issues,
        "technical_pass": not issues,
        "visual_review_required": True,
    }
