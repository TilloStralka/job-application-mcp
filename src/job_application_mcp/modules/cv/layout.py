"""Measure PDF geometry without returning CV text or page images."""

from pathlib import Path
import re

import pymupdf

# Match templates/cv/cv_style.sty, in PDF points.
SIDE_MARGIN = 2.0 * 72 / 2.54
TOP_MARGIN = 1.87 * 72 / 2.54
BOTTOM_MARGIN = 2.5 * 72 / 2.54
TOLERANCE = 3.0
MIN_OCCUPIED_HEIGHT_RATIO = 0.76
MAX_BOTTOM_GAP_RATIO = 0.22


def _outside(rect, bounds):
    return (
        rect.x0 < SIDE_MARGIN - TOLERANCE
        or rect.x1 > bounds.width - SIDE_MARGIN + TOLERANCE
        or rect.y0 < TOP_MARGIN - TOLERANCE
        or rect.y1 > bounds.height - BOTTOM_MARGIN + TOLERANCE
    )


def _overlaps(first, second):
    intersection = first & second
    return (intersection.width > TOLERANCE
            and intersection.height > max(TOLERANCE, 0.3 * min(first.height, second.height)))


def _footer(line, bounds):
    text = "".join(span["text"] for span in line["spans"]).strip()
    return line["bbox"][1] > bounds.height - 35 and (
        text.endswith("Lebenslauf") or bool(re.fullmatch(r"Seite\s+\d+", text))
    )


def inspect_layout(pdf_path: Path, latex_log: str, target_pages: int) -> dict:
    """Return hard failures and advisory balance signals without CV text."""
    if target_pages not in (1, 2):
        raise ValueError("target_pages must be 1 or 2")
    pages, warnings = [], []
    with pymupdf.open(pdf_path) as document:
        for page in document:
            bounds = page.rect
            body_bottom = bounds.height - BOTTOM_MARGIN
            body_height = body_bottom - TOP_MARGIN
            lines, blocks, footer_boxes = [], [], []
            for block in page.get_text("dict", flags=pymupdf.TEXTFLAGS_TEXT)["blocks"]:
                block_lines = []
                for line in block.get("lines", []):
                    rect = pymupdf.Rect(line["bbox"])
                    if _footer(line, bounds):
                        footer_boxes.append(rect)
                    else:
                        block_lines.append(rect)
                        lines.append(rect)
                if block_lines:
                    extent = pymupdf.Rect(block_lines[0])
                    for rect in block_lines[1:]:
                        extent |= rect
                    blocks.append(extent)
            words = []
            for word in page.get_text("words"):
                rect = pymupdf.Rect(word[:4])
                if any((rect & footer).get_area() >= rect.get_area() * 0.95
                       for footer in footer_boxes):
                    continue
                words.append(rect)
            images = [pymupdf.Rect(item["bbox"]) for item in page.get_image_info()]
            rects = words + images
            if rects:
                extent = pymupdf.Rect(rects[0])
                for rect in rects[1:]:
                    extent |= rect
                occupied = min(1.0, max(0.0, extent.height / body_height))
                top_gap = max(0.0, extent.y0 - TOP_MARGIN)
                bottom_gap = max(0.0, body_bottom - extent.y1)
            else:
                occupied = top_gap = 0.0
                bottom_gap = body_height
            line_overlaps = sum(_overlaps(a, b) for i, a in enumerate(lines) for b in lines[i + 1:])
            image_overlaps = sum(_overlaps(line, image) for line in lines for image in images)
            if line_overlaps:
                warnings.append(f"possible_text_overlap_page_{page.number + 1}")
            pages.append({
                "page": page.number + 1,
                "word_count": len(words),
                "words_outside_content_bounds": sum(_outside(rect, bounds) for rect in words),
                "images_outside_content_bounds": sum(_outside(rect, bounds) for rect in images),
                "image_count": len(images),
                "text_image_overlap_count": image_overlaps,
                "possible_text_line_overlaps": line_overlaps,
                "occupied_height_ratio": round(occupied, 3),
                "top_gap_pt": round(top_gap, 1),
                "bottom_gap_pt": round(bottom_gap, 1),
                "bottom_gap_ratio": round(bottom_gap / body_height, 3),
                "text_block_count": len(blocks),
                "text_blocks": [
                    {"x_pt": round(r.x0, 1), "y_pt": round(r.y0, 1),
                     "width_pt": round(r.width, 1), "height_pt": round(r.height, 1)}
                    for r in blocks[:100]
                ],
            })
    for page in pages:
        if page["word_count"] and (page["occupied_height_ratio"] < MIN_OCCUPIED_HEIGHT_RATIO
                                  or page["bottom_gap_ratio"] > MAX_BOTTOM_GAP_RATIO):
            warnings.append(f"underfilled_page_{page['page']}")
    overfull = re.findall(r"Overfull \\[hv]box(?:\s*\(([\d.]+)pt too (?:wide|high)\))?", latex_log)
    sizes = [float(size) for size in overfull if size]
    oversized = latex_log.count("CVLAYOUT_OVERSIZED_BLOCK")
    issues = []
    if len(pages) != target_pages:
        issues.append("page_count_mismatch")
    if overfull:
        issues.append("latex_overfull_box")
    if oversized:
        issues.append("cv_block_exceeds_page")
    if any(p["words_outside_content_bounds"] for p in pages):
        issues.append("text_outside_content_bounds")
    if any(p["images_outside_content_bounds"] for p in pages):
        issues.append("image_outside_content_bounds")
    if any(p["text_image_overlap_count"] for p in pages):
        issues.append("text_image_overlap")
    if any(not p["word_count"] for p in pages):
        issues.append("page_without_detectable_text")
    return {
        "target_pages": target_pages, "page_count": len(pages), "pages": pages,
        "overfull_boxes": len(overfull), "max_overfull_pt": max(sizes, default=0.0),
        "oversized_cv_blocks": oversized, "issues": issues, "warnings": warnings,
        "technical_pass": not issues, "visual_review_required": True,
    }
