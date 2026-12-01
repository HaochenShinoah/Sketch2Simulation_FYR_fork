"""Crop the cs4 drawing to its separation section: the drawing of Oracle 2.

Stream B-S1, step 1 (docs/optimization/sprint/briefs/BRIEF_B-S1_spec_loop.md).
The script opens the fork's drawing ``images/cs4.png``, checks its SHA-256,
paints white rectangles over what is left of the reaction section inside the
box (R-101 and its label, streams 5 and 7 with diamond 7), crops the box and
saves the result as PNG with no resizing. Nothing is drawn or written into the
image: the only change besides the crop is white paint.

It writes ``crop.json`` beside the PNG: the source path and its SHA-256, the
box, the white rectangles, the output size and SHA-256, and the SHA-256 of this
script. ``--verify`` recomputes the crop in memory and compares it with the
stored ``crop.json`` and PNG without writing anything.

Run from anywhere (paths default to the repository this script lives in):

    .venv\\Scripts\\python.exe tools\\sprint\\crop_oracle2.py
    .venv\\Scripts\\python.exe tools\\sprint\\crop_oracle2.py --verify
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import sys
from collections.abc import Sequence
from pathlib import Path

import PIL
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]

SOURCE = Path("images/cs4.png")
SOURCE_SHA256 = "f57a595a2ccbd01c6acc83fd64823fc641f6a3c193a2c02d220aa558e3cecf14"
OUT_DIR = Path("docs/optimization/sprint/oracle2")
OUT_PNG_NAME = "cs4_separation.png"
RECORD_NAME = "crop.json"
RECORD_FORMAT = "b-s1-crop-1"

# Pillow's convention: (left, top, right, bottom) in source pixels; right and
# bottom are exclusive. The left edge 491 is the first column of stream 9's
# horizontal run, so stream 9 enters at the left edge as the feed; stream 9's
# vertical stub under R-101 (columns 489-490) and stream 6 (to column 489) stay
# outside. The top edge 100 leaves out the legend row (it ends near row 60).
BOX = (491, 100, 1016, 573)

# Painted white in source coordinates before the crop. Each lies inside BOX.
WHITE_RECTS = (
    {
        "box": (491, 250, 522, 371),
        "covers": "R-101 inside the box with its heads, the arrowhead of stream 6, "
        "the arrow of stream 7 into R-101, and the line of streams 5 and 7 above "
        "stream 9",
    },
    {
        "box": (491, 296, 535, 331),
        "covers": "diamond 7",
    },
    {
        "box": (491, 378, 527, 446),
        "covers": "the line of streams 5 and 7 below stream 9, the corner and line "
        "of stream 5, and the label R-101",
    },
)

WHITE = (255, 255, 255)


class CropError(RuntimeError):
    """A crop that cannot be made as specified."""


class SourceHashMismatch(CropError):
    """The source drawing is not the file whose SHA-256 the script names."""


class BadBox(CropError):
    """A box or a rectangle lies outside the image, or outside the crop box."""


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(Path(path).read_bytes())


def script_sha256(path: Path) -> str:
    """SHA-256 of a text file as git stores it (CRLF read as LF)."""
    return sha256_bytes(Path(path).read_bytes().replace(b"\r\n", b"\n"))


def _check_box(
    box: Sequence[int], size: tuple[int, int], what: str
) -> tuple[int, int, int, int]:
    if len(box) != 4 or not all(isinstance(v, int) for v in box):
        raise BadBox(f"{what}: four whole pixel numbers expected, got {box!r}")
    left, top, right, bottom = box
    width, height = size
    if not (0 <= left < right <= width and 0 <= top < bottom <= height):
        raise BadBox(f"{what} {tuple(box)} does not lie inside the image {size}")
    return left, top, right, bottom


def _inside(inner: Sequence[int], outer: Sequence[int]) -> bool:
    return (
        outer[0] <= inner[0]
        and outer[1] <= inner[1]
        and inner[2] <= outer[2]
        and inner[3] <= outer[3]
    )


def _display(path: Path, root: Path) -> str:
    path = Path(path).resolve()
    try:
        return path.relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def render_crop(
    source: Path,
    *,
    expected_sha256: str,
    box: Sequence[int],
    rects: Sequence[dict],
) -> tuple[bytes, tuple[int, int], tuple[int, int]]:
    """Return (PNG bytes, source size, output size) of the painted crop."""
    data = Path(source).read_bytes()
    digest = sha256_bytes(data)
    if digest != expected_sha256:
        raise SourceHashMismatch(
            f"{source}: SHA-256 {digest} is not the expected {expected_sha256}"
        )
    with Image.open(io.BytesIO(data)) as opened:
        image = opened.convert("RGB")
    size = image.size
    crop_box = _check_box(box, size, "crop box")
    for number, rect in enumerate(rects, start=1):
        rect_box = _check_box(rect["box"], size, f"white rectangle {number}")
        if not _inside(rect_box, crop_box):
            raise BadBox(
                f"white rectangle {number} {rect_box} does not lie inside the "
                f"crop box {crop_box}"
            )
        image.paste(WHITE, rect_box)
    cropped = image.crop(crop_box)
    buffer = io.BytesIO()
    cropped.save(buffer, format="PNG")
    return buffer.getvalue(), size, cropped.size


def crop_drawing(
    source: Path,
    out_dir: Path,
    *,
    expected_sha256: str = SOURCE_SHA256,
    box: Sequence[int] = BOX,
    rects: Sequence[dict] = WHITE_RECTS,
    root: Path = ROOT,
    script: Path | None = None,
) -> dict:
    """Write the cropped PNG and crop.json into ``out_dir``; return the record."""
    png, source_size, output_size = render_crop(
        source, expected_sha256=expected_sha256, box=box, rects=rects
    )
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_png = out_dir / OUT_PNG_NAME
    out_png.write_bytes(png)
    script = Path(script) if script is not None else Path(__file__)
    record = {
        "format": RECORD_FORMAT,
        "source": _display(source, root),
        "source_sha256": expected_sha256,
        "source_size": list(source_size),
        "box": list(box),
        "box_convention": "left, top, right, bottom in source pixels; right and "
        "bottom exclusive (Pillow)",
        "white_rectangles": [
            {"box": list(rect["box"]), "covers": rect["covers"]} for rect in rects
        ],
        "white_rectangles_convention": "source pixels, painted white before the crop",
        "output": _display(out_png, root),
        "output_size": list(output_size),
        "output_sha256": sha256_bytes(png),
        "script": _display(script, root),
        "script_sha256": script_sha256(script),
        "script_sha256_basis": "file bytes with CRLF read as LF (as git stores them)",
        "pillow": PIL.__version__,
    }
    (out_dir / RECORD_NAME).write_text(
        json.dumps(record, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    return record


def verify(source: Path, out_dir: Path, *, root: Path = ROOT) -> list[str]:
    """Problems found when the stored crop is recomputed (empty: all equal)."""
    problems: list[str] = []
    record_path = Path(out_dir) / RECORD_NAME
    png_path = Path(out_dir) / OUT_PNG_NAME
    if not record_path.is_file() or not png_path.is_file():
        return [f"missing {record_path} or {png_path}"]
    record = json.loads(record_path.read_text(encoding="utf-8"))
    png, source_size, output_size = render_crop(
        source,
        expected_sha256=record["source_sha256"],
        box=tuple(record["box"]),
        rects=[
            {"box": tuple(r["box"]), "covers": r["covers"]}
            for r in record["white_rectangles"]
        ],
    )
    if record["source_sha256"] != SOURCE_SHA256:
        problems.append("crop.json names another source hash than the script")
    if list(record["box"]) != list(BOX):
        problems.append("crop.json holds another box than the script")
    if [list(r["box"]) for r in record["white_rectangles"]] != [
        list(r["box"]) for r in WHITE_RECTS
    ]:
        problems.append("crop.json holds other white rectangles than the script")
    if sha256_bytes(png) != record["output_sha256"]:
        problems.append("the recomputed crop differs from crop.json's output_sha256")
    if sha256_file(png_path) != record["output_sha256"]:
        problems.append("the stored PNG differs from crop.json's output_sha256")
    if list(output_size) != list(record["output_size"]):
        problems.append("the output size differs from crop.json")
    if script_sha256(Path(__file__)) != record["script_sha256"]:
        problems.append("this script differs from the one crop.json names")
    return problems


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--source", type=Path, default=ROOT / SOURCE)
    parser.add_argument("--out-dir", type=Path, default=ROOT / OUT_DIR)
    parser.add_argument(
        "--verify",
        action="store_true",
        help="recompute in memory and compare with the stored files; write nothing",
    )
    args = parser.parse_args(argv)
    if args.verify:
        problems = verify(args.source, args.out_dir)
        for problem in problems:
            print(f"MISMATCH: {problem}")
        print("crop verified" if not problems else f"{len(problems)} problem(s)")
        return 0 if not problems else 1
    record = crop_drawing(args.source, args.out_dir)
    print(
        json.dumps({k: record[k] for k in ("output", "output_size", "output_sha256")})
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
