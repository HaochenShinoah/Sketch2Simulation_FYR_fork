"""Stand-in tests of tools/sprint/crop_oracle2.py (stream B-S1, step 1).

A synthetic image checks that the box and the white rectangles are applied and
that crop.json's hashes match the files. The last tests recompute the
committed crop of the development drawing (Oracle 2) and compare it with the
committed PNG and crop.json.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "tools" / "sprint" / "crop_oracle2.py"


@pytest.fixture(scope="module")
def crop():
    spec = importlib.util.spec_from_file_location("_b_s1_crop_oracle2", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    try:
        spec.loader.exec_module(module)
        yield module
    finally:
        sys.modules.pop(spec.name, None)


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _synthetic(tmp_path: Path) -> tuple[Path, Image.Image]:
    image = Image.new("RGB", (40, 30))
    image.putdata([(x * 5, y * 7, 100) for y in range(30) for x in range(40)])
    path = tmp_path / "synthetic.png"
    image.save(path, format="PNG")
    return path, image


BOX = (5, 4, 35, 26)
RECTS = (
    {"box": (6, 5, 10, 9), "covers": "first"},
    {"box": (20, 10, 25, 20), "covers": "second"},
)


def test_box_and_rectangles_are_applied(crop, tmp_path):
    source, image = _synthetic(tmp_path)
    out_dir = tmp_path / "out"
    record = crop.crop_drawing(
        source,
        out_dir,
        expected_sha256=_sha(source),
        box=BOX,
        rects=RECTS,
        root=tmp_path,
    )
    with Image.open(out_dir / crop.OUT_PNG_NAME) as opened:
        out = opened.convert("RGB")
    assert out.size == (30, 22) == tuple(record["output_size"])
    for y in range(BOX[1], BOX[3]):
        for x in range(BOX[0], BOX[2]):
            painted = any(
                r["box"][0] <= x < r["box"][2] and r["box"][1] <= y < r["box"][3]
                for r in RECTS
            )
            expected = (255, 255, 255) if painted else image.getpixel((x, y))
            assert out.getpixel((x - BOX[0], y - BOX[1])) == expected, (x, y)


def test_record_hashes_match_the_files(crop, tmp_path):
    source, _ = _synthetic(tmp_path)
    out_dir = tmp_path / "out"
    crop.crop_drawing(
        source,
        out_dir,
        expected_sha256=_sha(source),
        box=BOX,
        rects=RECTS,
        root=tmp_path,
    )
    record = json.loads((out_dir / crop.RECORD_NAME).read_text(encoding="utf-8"))
    assert record["format"] == "b-s1-crop-1"
    assert record["source"] == "synthetic.png"
    assert record["source_sha256"] == _sha(source)
    assert record["output"] == "out/cs4_separation.png"
    assert record["output_sha256"] == _sha(out_dir / crop.OUT_PNG_NAME)
    assert (
        record["script_sha256"]
        == hashlib.sha256(SCRIPT.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    )
    assert record["box"] == list(BOX)
    assert [r["box"] for r in record["white_rectangles"]] == [
        list(r["box"]) for r in RECTS
    ]
    assert record["source_size"] == [40, 30]


def test_wrong_source_hash_is_refused_and_writes_nothing(crop, tmp_path):
    source, _ = _synthetic(tmp_path)
    out_dir = tmp_path / "out"
    with pytest.raises(crop.SourceHashMismatch):
        crop.crop_drawing(
            source, out_dir, expected_sha256="0" * 64, box=BOX, rects=RECTS
        )
    assert not out_dir.exists()


@pytest.mark.parametrize(
    ("box", "rects"),
    [
        ((5, 4, 41, 26), ()),  # box wider than the image
        ((10, 4, 10, 26), ()),  # empty box
        (BOX, ({"box": (2, 5, 10, 9), "covers": "outside the box"},)),
        (BOX, ({"box": (6, 5, 10, 31), "covers": "outside the image"},)),
    ],
)
def test_bad_boxes_are_refused(crop, tmp_path, box, rects):
    source, _ = _synthetic(tmp_path)
    with pytest.raises(crop.BadBox):
        crop.render_crop(source, expected_sha256=_sha(source), box=box, rects=rects)


def test_render_is_deterministic(crop, tmp_path):
    source, _ = _synthetic(tmp_path)
    first = crop.render_crop(source, expected_sha256=_sha(source), box=BOX, rects=RECTS)
    second = crop.render_crop(
        source, expected_sha256=_sha(source), box=BOX, rects=RECTS
    )
    assert first == second


def test_committed_crop_matches_the_script(crop):
    assert crop.verify(ROOT / "case" / "cs4" / "cs4.png", ROOT / crop.OUT_DIR) == []


def test_committed_record_names_the_drawing_and_the_box(crop):
    record = json.loads(
        (ROOT / crop.OUT_DIR / crop.RECORD_NAME).read_text(encoding="utf-8")
    )
    assert record["source"] == "images/cs4.png"
    assert (
        record["source_sha256"]
        == _sha(ROOT / "case" / "cs4" / "cs4.png")
        == crop.SOURCE_SHA256
    )
    assert record["output"] == "docs/optimization/sprint/oracle2/cs4_separation.png"
    assert record["box"] == list(crop.BOX)
    for rect in record["white_rectangles"]:
        left, top, right, bottom = rect["box"]
        assert crop.BOX[0] <= left < right <= crop.BOX[2]
        assert crop.BOX[1] <= top < bottom <= crop.BOX[3]
