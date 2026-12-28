"""Real XeLaTeX integration when a usable system format is installed."""
import hashlib
import shutil
import subprocess

from PIL import Image, ImageDraw
import pymupdf
import pytest

from job_application_mcp.modules.cv import build, fit

pytestmark = pytest.mark.skipif(
    not shutil.which("xelatex") or not shutil.which("kpsewhich")
    or subprocess.run(["kpsewhich", "xelatex.fmt"], capture_output=True).returncode != 0,
    reason="Working XeLaTeX format is not installed",
)


def test_real_two_page_fit_preserves_evidence_and_photo(tmp_path, monkeypatch):
    inp, out = tmp_path / "input", tmp_path / "output"
    inp.mkdir()
    out.mkdir()
    source = out / "cv_output.md"
    content = """# Alex Example
## Contact
[GitHub](https://example.test)
## Professional Profile
This is a fictional data engineer in a synthetic regression fixture.
## Core Skills
### Engineering
- Python | 5
- SQL | 3
### Scientific expertise
- Measurement analysis | 5
## Professional Experience
"""
    for i in range(1, 8):
        content += f"""### Synthetic role {i}
**2020 – 2021**
- Role {i} start marker: prepared reproducible integration workflows for a synthetic application.
- Designed automated checks and maintained engineering documentation for the synthetic application.
- Built data models and validation routines to make sample outputs more reliable.
- Role {i} end marker: wrote stakeholder documentation for the synthetic workflow and test environment.
"""
    content += """## Education
### Synthetic University
- Fictional degree entry.
"""
    source.write_text(content)
    image = Image.new("RGB", (480, 600), "#eee")
    draw = ImageDraw.Draw(image)
    draw.ellipse((140, 80, 340, 280), fill="#789")
    draw.rounded_rectangle((80, 300, 400, 560), radius=80, fill="#456")
    original = inp / "cv_photo.png"
    image.save(original)
    photo_hash = hashlib.sha256(original.read_bytes()).digest()
    monkeypatch.setattr(build, "SOURCE", source)
    monkeypatch.setattr(build, "INPUT_DIR", inp)
    monkeypatch.setattr(build, "OUTPUT_TEX", out / "cv_output.tex")
    monkeypatch.setattr(build, "OUTPUT_PDF", out / "cv_output.pdf")
    result = fit.fit_cv_layout(2)
    assert result["published"] and result["attempt_count"] <= 3
    assert result["report"]["technical_pass"]
    assert source.read_text() == content
    assert hashlib.sha256(original.read_bytes()).digest() == photo_hash
    with pymupdf.open(out / "cv_output.pdf") as document:
        assert len(document) == 2
        assert document[0].get_image_info() and not document[1].get_image_info()
        assert document[0].get_links()
        for i in range(1, 8):
            assert any(f"Synthetic role {i}" in p.get_text()
                       and f"Role {i} start marker" in p.get_text()
                       and f"Role {i} end marker" in p.get_text()
                       for p in document)
