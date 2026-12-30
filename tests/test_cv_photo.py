"""Synthetic local photos only; the original evidence file is never edited."""

from pathlib import Path

import pytest
from PIL import Image
import pymupdf
from io import BytesIO

from job_application_mcp.modules.cv import photo


@pytest.fixture
def dirs(tmp_path):
    source, output = tmp_path / "input", tmp_path / "output"
    source.mkdir()
    return source, output


def create_photo(path: Path, size=(1000, 800)):
    image = Image.new("RGB", size, "#ccc")
    image.save(path)
    return path


def test_single_embedded_pdf_photo_is_cropped_without_changing_original(dirs, monkeypatch):
    source, output = dirs
    data = BytesIO()
    Image.new("RGB", (800, 1000), "#ccc").save(data, format="PNG")
    original = source / "Foto.pdf"
    with pymupdf.open() as document:
        page = document.new_page(width=400, height=500)
        page.insert_image(page.rect, stream=data.getvalue())
        document.save(original)
    before = original.read_bytes()
    monkeypatch.setattr(photo, "_detect_faces", lambda _: [(250, 150, 200, 250)])
    result = photo.prepare_cv_photo(source, output)
    assert result.status == "face_centered" and result.path.is_file()
    assert original.read_bytes() == before


def test_missing_photo_creates_no_output(dirs):
    source, output = dirs
    result = photo.prepare_cv_photo(source, output)
    assert result.status == "missing"
    assert result.path is None
    assert not output.exists()


def test_single_face_crop_preserves_original_and_metadata_is_removed(dirs, monkeypatch):
    source, output = dirs
    original = create_photo(source / "CV_PHOTO.JPG")
    original_bytes = original.read_bytes()
    monkeypatch.setattr(photo, "_detect_faces", lambda _: [(700, 160, 120, 150)])
    result = photo.prepare_cv_photo(source, output)
    assert result.status == "face_centered"
    assert result.warnings == ()
    assert result.path == output / photo.OUTPUT_FILENAME
    with Image.open(result.path) as cropped:
        assert cropped.size == photo.OUTPUT_SIZE
        assert cropped.format == "JPEG"
        assert not cropped.getexif()
    assert original.read_bytes() == original_bytes
    assert sorted(p.name for p in source.iterdir()) == ["CV_PHOTO.JPG"]


def test_portrait_crop_follows_off_center_face():
    box, fits = photo._portrait_box((1000, 800), (700, 160, 120, 150))
    x0, y0, x1, y1 = box
    assert fits
    assert (x1 - x0) * 5 == (y1 - y0) * 4
    assert x0 > 500  # more than a generic center crop
    assert x0 <= 700 <= 820 <= x1
    assert y0 <= 160 <= 310 <= y1
    assert 0.3 < (235 - y0) / (y1 - y0) < 0.5


def test_no_face_is_explicit_centered_fallback(dirs, monkeypatch):
    source, output = dirs
    create_photo(source / "cv_photo.png")
    monkeypatch.setattr(photo, "_detect_faces", lambda _: [])
    result = photo.prepare_cv_photo(source, output)
    assert result.path is not None
    assert result.status == "center_crop"
    assert result.warnings == ("no_face_detected_center_crop",)


def test_detector_unavailable_does_not_prevent_build(dirs, monkeypatch):
    source, output = dirs
    create_photo(source / "cv_photo.png")

    def unavailable(_):
        raise RuntimeError("detector not available")

    monkeypatch.setattr(photo, "_detect_faces", unavailable)
    result = photo.prepare_cv_photo(source, output)
    assert result.path is not None
    assert result.status == "center_crop"
    assert result.warnings == ("face_detector_unavailable_center_crop",)


def test_multiple_faces_emit_no_asset(dirs, monkeypatch):
    source, output = dirs
    create_photo(source / "cv_photo.png")
    monkeypatch.setattr(photo, "_detect_faces", lambda _: [(10, 10, 100, 100), (500, 300, 100, 100)])
    result = photo.prepare_cv_photo(source, output)
    assert result.status == "multiple_faces"
    assert result.path is None
    assert not output.exists()


def test_multiple_source_files_are_ambiguous(dirs):
    source, output = dirs
    create_photo(source / "cv_photo.jpg")
    create_photo(source / "cv_photo.png")
    result = photo.prepare_cv_photo(source, output)
    assert result.status == "ambiguous"
    assert result.path is None


def test_invalid_and_oversized_images_are_rejected(dirs, monkeypatch):
    source, output = dirs
    bad = source / "cv_photo.jpg"
    bad.write_text("not an image")
    assert photo.prepare_cv_photo(source, output).status == "invalid_photo"
    create_photo(bad)
    monkeypatch.setattr(photo, "MAX_PIXELS", 10_000)
    assert photo.prepare_cv_photo(source, output).status == "invalid_photo"
    monkeypatch.setattr(photo, "MAX_FILE_BYTES", 10)
    assert photo.prepare_cv_photo(source, output).status == "invalid_photo"
    assert not output.exists()


def test_original_exif_orientation_is_applied_before_detection(dirs, monkeypatch):
    source, output = dirs
    original = source / "cv_photo.jpg"
    image = Image.new("RGB", (800, 400), "white")
    exif = image.getexif()
    exif[274] = 6  # Rotate 90 degrees clockwise.
    image.save(original, exif=exif)
    seen = []

    def detect(image):
        seen.append(image.size)
        return []

    monkeypatch.setattr(photo, "_detect_faces", detect)
    result = photo.prepare_cv_photo(source, output)
    assert seen == [(400, 800)]
    with Image.open(result.path) as image:
        assert not image.getexif()
    with Image.open(original) as image:
        assert image.getexif()[274] == 6


def test_source_and_output_symlinks_are_not_followed(dirs, tmp_path, monkeypatch):
    source, output = dirs
    outside = create_photo(tmp_path / "outside.jpg")
    original = outside.read_bytes()
    (source / "cv_photo.jpg").symlink_to(outside)
    assert photo.prepare_cv_photo(source, output).path is None
    (source / "cv_photo.jpg").unlink()
    create_photo(source / "cv_photo.jpg")
    output.mkdir()
    target = output / photo.OUTPUT_FILENAME
    target.symlink_to(outside)
    monkeypatch.setattr(photo, "_detect_faces", lambda _: [])
    assert photo.prepare_cv_photo(source, output).status == "output_error"
    assert outside.read_bytes() == original
    assert target.is_symlink()


def test_output_must_not_be_inside_input(dirs):
    source, _ = dirs
    create_photo(source / "cv_photo.jpg")
    result = photo.prepare_cv_photo(source, source / "derived")
    assert result.status == "unsafe_path"
    assert result.path is None


def test_real_local_detector_returns_no_faces_for_blank_image():
    # Keep fixtures synthetic; a blank image also checks that the installed
    # cascade is available rather than silently relying on the fallback.
    assert photo._detect_faces(Image.new("RGB", (240, 240), "white")) == []


def test_face_too_wide_for_crop_is_flagged_for_visual_review(dirs, monkeypatch):
    source, output = dirs
    create_photo(source / "cv_photo.png", size=(600, 400))
    monkeypatch.setattr(photo, "_detect_faces", lambda _: [(40, 100, 520, 200)])
    result = photo.prepare_cv_photo(source, output)
    assert result.path is not None
    assert result.status == "face_crop_limited"
    assert result.warnings == ("face_crop_limited_review_required",)


def test_missing_photo_never_returns_a_stale_derived_asset(dirs):
    source, output = dirs
    output.mkdir()
    target = create_photo(output / photo.OUTPUT_FILENAME)
    previous = target.read_bytes()
    result = photo.prepare_cv_photo(source, output)
    assert result.path is None
    assert result.status == "missing"
    assert target.read_bytes() == previous
