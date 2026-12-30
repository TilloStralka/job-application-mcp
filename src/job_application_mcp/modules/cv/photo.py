"""Prepare an optional local CV photograph without touching the supplied image."""

from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO
import os
from pathlib import Path
import stat
import tempfile

from PIL import Image, ImageOps, UnidentifiedImageError
import pymupdf


PHOTO_FILENAMES = frozenset({"cv_photo.jpg", "cv_photo.jpeg", "cv_photo.png",
                             "cv_photo.pdf", "foto.pdf"})
OUTPUT_FILENAME = "cv_photo_render.jpg"
OUTPUT_SIZE = (480, 600)  # 4:5 portrait
MAX_FILE_BYTES = 20 * 1024 * 1024
MAX_PIXELS = 20_000_000


@dataclass(frozen=True)
class PhotoResult:
    """Only embed the generated asset when path is not None."""

    path: Path | None
    status: str
    warnings: tuple[str, ...] = ()


def _contains_symlink(path: Path) -> bool:
    # Do not resolve first: that would hide symlinks in user-controlled paths.
    return any(part.is_symlink() for part in (path, *path.parents))


def _detect_faces(image: Image.Image) -> list[tuple[int, int, int, int]]:
    """Locate faces with a bundled offline cascade; never identify people."""
    import cv2
    import numpy as np

    classifier = cv2.CascadeClassifier(
        str(Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml")
    )
    if classifier.empty():
        raise RuntimeError("Bundled face detector unavailable.")
    gray = image.convert("L")
    gray.thumbnail((1200, 1200), Image.Resampling.LANCZOS)
    sx, sy = image.width / gray.width, image.height / gray.height
    found = classifier.detectMultiScale(
        np.asarray(gray), scaleFactor=1.1, minNeighbors=5, minSize=(30, 30)
    )
    return [
        (round(x * sx), round(y * sy), round(w * sx), round(h * sy))
        for x, y, w, h in found
    ]


def _portrait_box(
    size: tuple[int, int], face: tuple[int, int, int, int] | None = None
) -> tuple[tuple[int, int, int, int], bool]:
    """Return a clamped, 4:5 crop and whether the face fits its framing."""
    width, height = size
    # Integer multiples guarantee exact portrait aspect ratio.
    max_units = min(width // 4, height // 5)
    if max_units < 1:
        raise ValueError("Photo is too small to crop.")
    if face is None:
        units = max_units
        cx, cy = width / 2, height / 2
        desired_y = 0.5
    else:
        x, y, w, h = face
        # A head-and-shoulders framing with more space beneath than above.
        desired_height = max(2.6 * h, 2.3 * w / 0.8)
        units = min(max_units, max(1, round(desired_height / 5)))
        cx, cy = x + w / 2, y + h / 2
        desired_y = 0.40
    cw, ch = 4 * units, 5 * units
    left = min(max(round(cx - cw / 2), 0), width - cw)
    top = min(max(round(cy - desired_y * ch), 0), height - ch)
    right, bottom = left + cw, top + ch
    fits = face is None or (
        left <= x and top <= y and right >= x + w and bottom >= y + h
    )
    return (left, top, right, bottom), fits


def _read_image(path: Path) -> Image.Image:
    # Reject symlinks and special files before Pillow decodes anything. NOFOLLOW
    # also protects the final component if it changes between checking/opening.
    if _contains_symlink(path):
        raise ValueError("Photo must not be a symbolic link.")
    if not stat.S_ISREG(path.stat().st_mode):
        raise ValueError("Photo must be a regular file.")
    fd = os.open(
        path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    )
    with os.fdopen(fd, "rb") as source:
        metadata = os.fstat(source.fileno())
        if not stat.S_ISREG(metadata.st_mode) or metadata.st_size > MAX_FILE_BYTES:
            raise ValueError("Photo exceeds the file-size limit or is not regular.")
        data = source.read(MAX_FILE_BYTES + 1)
        if len(data) > MAX_FILE_BYTES:
            raise ValueError("Photo exceeds the file-size limit.")
    if path.suffix.casefold() == ".pdf":
        # Accept a single embedded portrait, avoiding arbitrary page rendering.
        with pymupdf.open(stream=data, filetype="pdf") as document:
            if document.page_count != 1:
                raise ValueError("Photo PDF must have exactly one page.")
            images = document[0].get_images()
            if len(images) != 1 or images[0][2] * images[0][3] > MAX_PIXELS:
                raise ValueError("Photo PDF must contain one suitably sized image.")
            data = document.extract_image(images[0][0])["image"]
            if len(data) > MAX_FILE_BYTES:
                raise ValueError("Embedded photo exceeds the file-size limit.")
    with Image.open(BytesIO(data)) as image:
        if image.format not in {"JPEG", "PNG"}:
            raise ValueError("Photo must contain JPEG or PNG data.")
        if getattr(image, "n_frames", 1) != 1:
            raise ValueError("Animated photos are not supported.")
        if image.width * image.height > MAX_PIXELS:
            raise ValueError("Photo exceeds the pixel limit.")
        if min(image.size) < 40:
            raise ValueError("Photo resolution is too small.")
        upright = ImageOps.exif_transpose(image)
        # Flatten any transparent PNG on white, preserving a natural CV
        # background. Reconstruct RGB pixels rather than passing metadata.
        rgba = upright.convert("RGBA")
        clean = Image.new("RGB", rgba.size, "white")
        clean.paste(rgba, mask=rgba.getchannel("A"))
        return clean


def _save_portrait(image: Image.Image, output_dir: Path) -> Path:
    target = output_dir / OUTPUT_FILENAME
    if _contains_symlink(target):
        raise ValueError("Photo output must not use a symbolic link.")
    output_dir.mkdir(parents=True, exist_ok=True)
    # Write a complete new JPEG first. Never follow or overwrite another path
    # in place; os.replace preserves the original even in case of failure.
    fd, temporary_name = tempfile.mkstemp(
        prefix=".cv-photo-", suffix=".jpg", dir=output_dir
    )
    os.close(fd)
    temporary = Path(temporary_name)
    try:
        image.save(temporary, format="JPEG", quality=92, optimize=True)
        if _contains_symlink(target):
            raise ValueError("Photo output must not use a symbolic link.")
        os.replace(temporary, target)
    finally:
        temporary.unlink(missing_ok=True)
    return target


def prepare_cv_photo(input_dir: Path, output_dir: Path) -> PhotoResult:
    """Select and derive a portrait from a single optional named local file.

    A single detected face determines the crop; a face-free or unavailable
    detector falls back to a centered crop and requests visual review.
    Multiple faces, ambiguous inputs, and unsafe files emit no photo. Only
    the fixed derived output filename may be written; no source is changed.
    """
    input_dir, output_dir = Path(input_dir), Path(output_dir)
    try:
        if _contains_symlink(input_dir) or _contains_symlink(output_dir):
            return PhotoResult(None, "unsafe_path", ("photo_path_is_symlink",))
        if not input_dir.exists():
            return PhotoResult(None, "missing")
        if not input_dir.is_dir():
            return PhotoResult(None, "unsafe_path", ("photo_input_not_directory",))
        # Never put generated assets into the evidence input directory.
        if output_dir.resolve().is_relative_to(input_dir.resolve()):
            return PhotoResult(None, "unsafe_path", ("photo_output_inside_input",))
        matches = [
            entry for entry in input_dir.iterdir()
            if entry.name.casefold() in PHOTO_FILENAMES
        ]
        if not matches:
            return PhotoResult(None, "missing")
        if len(matches) > 1:
            return PhotoResult(None, "ambiguous", ("multiple_cv_photo_files",))
        image = _read_image(matches[0])
    except (OSError, ValueError, RuntimeError, UnidentifiedImageError, Image.DecompressionBombError):
        return PhotoResult(None, "invalid_photo", ("photo_invalid_or_unsafe",))

    warnings: list[str] = []
    try:
        faces = _detect_faces(image)
    except Exception:  # an optional local CV detector must not stop CV rendering
        faces = []
        warnings.append("face_detector_unavailable_center_crop")
    if len(faces) > 1:
        return PhotoResult(None, "multiple_faces", ("multiple_faces_choose_single_portrait",))
    if not faces and not warnings:
        warnings.append("no_face_detected_center_crop")
    crop_box, fully_framed = _portrait_box(image.size, faces[0] if faces else None)
    if not fully_framed:
        warnings.append("face_crop_limited_review_required")
    status = (
        "face_centered" if faces and fully_framed
        else "face_crop_limited" if faces
        else "center_crop"
    )
    try:
        cropped = image.crop(crop_box).resize(OUTPUT_SIZE, Image.Resampling.LANCZOS)
        path = _save_portrait(cropped, output_dir)
    except (OSError, ValueError):
        return PhotoResult(None, "output_error", ("photo_output_invalid_or_unsafe",))
    return PhotoResult(path, status, tuple(warnings))
