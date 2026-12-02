"""Draw a development case from its source sheet: a clean and a degraded rendering.

Stream C-R, brief step 2 (Oracle 3). Usage, from the repository root:

    python tools/sprint/draw_oracle3.py [--source <source.json>] [--out-dir <folder>]

Defaults: ``docs/optimization/sprint/dev_cases/oracle3/source.json``, and the folder
of the source sheet. Writes into the out folder:

- ``<case>_clean.png``: tags, a legend of tags and names, stream numbers, printed values;
- ``<case>_degraded.png``: the same drawing with the generic tags and no legend, then a
  lower resolution, a slight rotation and JPEG compression artefacts (it stands in for a
  scanned figure);
- ``drawing.json``: the SHA-256 of the source sheet, of this script and of both images,
  the image sizes and the degradation settings.

Every tag, name, stream label and printed text, and the layout, come from the block
``drawing`` of the source sheet; the printed value texts are keyed there by the ids of
the source sheet's lines. This script holds none of them: only the drawing of the
symbols, the font sizes and the degradation settings below. It is deterministic (Pillow
only, Pillow's own font, no clock, no random number, no model call), so two runs give
the same bytes.

Exit codes: 0 done; 2 the source sheet was refused (not JSON, or a field of its block
``drawing`` is missing or names an unknown line, unit or junction).
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import math
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import PIL
from PIL import Image, ImageDraw, ImageFont

REPO = Path(__file__).resolve().parents[2]
DEFAULT_SOURCE = REPO / "docs" / "optimization" / "sprint" / "dev_cases" / "oracle3" / "source.json"
DRAWING_FORMAT = "c-r-drawing-1"

# -- the degradation of the second rendering (fixed here; written into drawing.json) --
DEGRADE_SCALE = 0.62
DEGRADE_ROTATE_DEG = 1.3
DEGRADE_JPEG_QUALITY = 35
DEGRADE_JPEG_SUBSAMPLING = 2  # Pillow's code for 4:2:0

# -- the look (pixels of the clean rendering) --
FONT_TAG, FONT_VALUE, FONT_LEGEND, FONT_LABEL, FONT_END = 19, 17, 18, 14, 18
LINE, OUTLINE = 2, 3
PUMP_R, EXCHANGER_R, JUNCTION_R = 24, 26, 5
COLUMN_W, COLUMN_H = 84, 620
DRUM_W, DRUM_H = 170, 52
DIAMOND = 14
ARROW_LEN, ARROW_HALF = 12, 6
BLACK, WHITE = (0, 0, 0), (255, 255, 255)
SYMBOLS = ("pump", "exchanger", "column", "drum")


class SourceRefused(ValueError):
    """The source sheet cannot be drawn: a missing field or an unknown reference."""


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(Path(path).read_bytes())


def _font(size: int) -> ImageFont.FreeTypeFont:
    # Pillow's own scalable font: the same file on every machine with this Pillow.
    return ImageFont.load_default(size=size)


def _point(value: Any, what: str) -> tuple[float, float]:
    if (
        not isinstance(value, Sequence)
        or len(value) != 2
        or not all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in value)
    ):
        raise SourceRefused(f"{what}: a point [x, y] is needed, got {value!r}")
    return float(value[0]), float(value[1])


def check_drawing(source: Mapping[str, Any]) -> dict[str, Any]:
    """The block ``drawing`` of a source sheet, checked; :class:`SourceRefused` else."""
    if not isinstance(source, Mapping):
        raise SourceRefused("the source sheet is not a JSON object")
    case = source.get("case")
    if not isinstance(case, str) or not case.strip():
        raise SourceRefused("the source sheet names no case")
    drawing = source.get("drawing")
    if not isinstance(drawing, Mapping):
        raise SourceRefused("the source sheet has no block 'drawing'")
    for key in ("canvas", "legend", "units", "junctions", "streams", "printed"):
        if key not in drawing:
            raise SourceRefused(f"the block 'drawing' has no {key!r}")
    canvas = drawing["canvas"]
    if not (
        isinstance(canvas, Mapping)
        and isinstance(canvas.get("width"), int)
        and isinstance(canvas.get("height"), int)
        and canvas["width"] > 0
        and canvas["height"] > 0
    ):
        raise SourceRefused("the canvas needs a whole width and height")
    tags: set[str] = set()
    for unit in drawing["units"]:
        for key in ("tag", "generic_tag", "name", "symbol", "at", "tag_at"):
            if key not in unit:
                raise SourceRefused(f"a unit has no {key!r}: {unit!r}")
        if unit["symbol"] not in SYMBOLS:
            raise SourceRefused(f"unit {unit['tag']}: symbol {unit['symbol']!r} is not one of {SYMBOLS}")
        _point(unit["at"], f"unit {unit['tag']}")
        _point(unit["tag_at"], f"unit {unit['tag']}")
        tags.add(unit["tag"])
    nodes = set(tags)
    for junction in drawing["junctions"]:
        _point(junction.get("at"), f"junction {junction.get('id')!r}")
        nodes.add(junction["id"])
    for stream in drawing["streams"]:
        for key in ("label", "from", "to", "points", "label_at"):
            if key not in stream:
                raise SourceRefused(f"a stream has no {key!r}: {stream!r}")
        for end in ("from", "to"):
            if stream[end] is not None and stream[end] not in nodes:
                raise SourceRefused(f"stream {stream['label']}: {end} {stream[end]!r} is no unit or junction")
        if len(stream["points"]) < 2:
            raise SourceRefused(f"stream {stream['label']}: at least two points are needed")
        for point in stream["points"]:
            _point(point, f"stream {stream['label']}")
        _point(stream["label_at"], f"stream {stream['label']}")
        if "end_text" in stream:
            _point(stream["end_text"].get("at"), f"stream {stream['label']} end text")
    ids = {line.get("id") for line in source.get("values") or ()}
    for line_id, item in drawing["printed"].items():
        if line_id not in ids:
            raise SourceRefused(f"printed text {line_id!r} names no line of the source sheet")
        if not isinstance(item.get("text"), str) or not item["text"]:
            raise SourceRefused(f"printed text {line_id!r} is empty")
        _point(item.get("at"), f"printed text {line_id!r}")
    legend = drawing["legend"]
    if not (legend.get("columns_x") and legend.get("rows_y")):
        raise SourceRefused("the legend needs columns_x and rows_y")
    return dict(drawing)


# --------------------------------------------------------------------------- drawing


def _arrow(draw: ImageDraw.ImageDraw, tail: tuple[float, float], head: tuple[float, float]) -> None:
    dx, dy = head[0] - tail[0], head[1] - tail[1]
    length = math.hypot(dx, dy) or 1.0
    ux, uy = dx / length, dy / length
    bx, by = head[0] - ux * ARROW_LEN, head[1] - uy * ARROW_LEN
    left = (bx - uy * ARROW_HALF, by + ux * ARROW_HALF)
    right = (bx + uy * ARROW_HALF, by - ux * ARROW_HALF)
    draw.polygon([head, left, right], fill=BLACK)


def _outlet_direction(tag: str, streams: Sequence[Mapping[str, Any]]) -> tuple[float, float]:
    for stream in streams:
        if stream["from"] == tag:
            (x0, y0), (x1, y1) = stream["points"][0], stream["points"][1]
            length = math.hypot(x1 - x0, y1 - y0) or 1.0
            return (x1 - x0) / length, (y1 - y0) / length
    return 1.0, 0.0


def _pump(draw: ImageDraw.ImageDraw, at: tuple[float, float], direction: tuple[float, float]) -> None:
    x, y = at
    draw.ellipse([x - PUMP_R, y - PUMP_R, x + PUMP_R, y + PUMP_R], outline=BLACK, width=OUTLINE, fill=WHITE)
    ux, uy = direction
    tip = (x + ux * PUMP_R * 0.62, y + uy * PUMP_R * 0.62)
    back = (x - ux * PUMP_R * 0.42, y - uy * PUMP_R * 0.42)
    half = PUMP_R * 0.5
    draw.polygon(
        [tip, (back[0] - uy * half, back[1] + ux * half), (back[0] + uy * half, back[1] - ux * half)],
        outline=BLACK,
        width=2,
    )


def _exchanger(draw: ImageDraw.ImageDraw, at: tuple[float, float]) -> None:
    x, y = at
    r = EXCHANGER_R
    draw.ellipse([x - r, y - r, x + r, y + r], outline=BLACK, width=OUTLINE, fill=WHITE)
    # a tube path through the shell: in at the lower left, out at the upper right
    k = r * 0.7071
    path = [(x - k, y + k), (x - r * 0.25, y - r * 0.15), (x + r * 0.25, y + r * 0.15), (x + k, y - k)]
    draw.line(path, fill=BLACK, width=2)
    _arrow(draw, path[-2], path[-1])


def _column(draw: ImageDraw.ImageDraw, at: tuple[float, float]) -> None:
    x, y = at
    box = [x - COLUMN_W / 2, y - COLUMN_H / 2, x + COLUMN_W / 2, y + COLUMN_H / 2]
    draw.rounded_rectangle(box, radius=COLUMN_W / 2, outline=BLACK, width=OUTLINE, fill=WHITE)
    top, bottom = box[1] + COLUMN_W * 0.75, box[3] - COLUMN_W * 0.75
    trays = 18
    for i in range(trays):
        ty = top + (bottom - top) * i / (trays - 1)
        if i % 2:
            draw.line([(box[0] + 6, ty), (x + COLUMN_W * 0.2, ty)], fill=BLACK, width=1)
        else:
            draw.line([(x - COLUMN_W * 0.2, ty), (box[2] - 6, ty)], fill=BLACK, width=1)


def _drum(draw: ImageDraw.ImageDraw, at: tuple[float, float]) -> None:
    x, y = at
    box = [x - DRUM_W / 2, y - DRUM_H / 2, x + DRUM_W / 2, y + DRUM_H / 2]
    draw.rounded_rectangle(box, radius=DRUM_H / 2, outline=BLACK, width=OUTLINE, fill=WHITE)


def _diamond(draw: ImageDraw.ImageDraw, at: tuple[float, float], text: str, font: Any) -> None:
    x, y = at
    d = DIAMOND
    draw.polygon([(x, y - d), (x + d, y), (x, y + d), (x - d, y)], outline=BLACK, width=2, fill=WHITE)
    draw.text((x, y), text, font=font, fill=BLACK, anchor="mm")


def render(source: Mapping[str, Any], *, generic: bool) -> Image.Image:
    """One rendering of the block ``drawing``: with the tags and the legend, or with the
    generic tags and no legend (``generic=True``), at the canvas size."""
    drawing = check_drawing(source)
    canvas = drawing["canvas"]
    img = Image.new("RGB", (canvas["width"], canvas["height"]), WHITE)
    draw = ImageDraw.Draw(img)
    f_tag, f_value, f_legend = _font(FONT_TAG), _font(FONT_VALUE), _font(FONT_LEGEND)
    f_label, f_end = _font(FONT_LABEL), _font(FONT_END)
    streams = drawing["streams"]

    if not generic:
        legend = drawing["legend"]
        cols, rows = legend["columns_x"], legend["rows_y"]
        for i, unit in enumerate(drawing["units"]):
            col, row = i % len(cols), i // len(cols)
            if row >= len(rows):
                raise SourceRefused("the legend has fewer places than units")
            draw.text((cols[col], rows[row]), f"{unit['tag']}  {unit['name']}", font=f_legend, fill=BLACK, anchor="la")
        if legend.get("rule_y") is not None:
            y = legend["rule_y"]
            draw.line([(20, y), (canvas["width"] - 20, y)], fill=BLACK, width=1)

    # streams first, so that the symbols sit on top of the line ends
    for stream in streams:
        points = [_point(p, stream["label"]) for p in stream["points"]]
        draw.line(points, fill=BLACK, width=LINE, joint="curve")
        _arrow(draw, points[-2], points[-1])
        if "end_text" in stream:
            draw.text(_point(stream["end_text"]["at"], "end"), stream["end_text"]["text"], font=f_end, fill=BLACK, anchor="lm")
    for junction in drawing["junctions"]:
        x, y = _point(junction["at"], junction["id"])
        draw.ellipse([x - JUNCTION_R, y - JUNCTION_R, x + JUNCTION_R, y + JUNCTION_R], fill=BLACK)

    for unit in drawing["units"]:
        at = _point(unit["at"], unit["tag"])
        symbol = unit["symbol"]
        if symbol == "pump":
            _pump(draw, at, _outlet_direction(unit["tag"], streams))
        elif symbol == "exchanger":
            _exchanger(draw, at)
        elif symbol == "column":
            _column(draw, at)
        else:
            _drum(draw, at)
        tag = unit["generic_tag"] if generic else unit["tag"]
        draw.text(_point(unit["tag_at"], unit["tag"]), tag, font=f_tag, fill=BLACK, anchor="mm")

    for stream in streams:
        _diamond(draw, _point(stream["label_at"], stream["label"]), stream["label"], f_label)
    for line_id, item in drawing["printed"].items():
        draw.text(_point(item["at"], line_id), item["text"], font=f_value, fill=BLACK, anchor="lm")
    return img


def degrade(img: Image.Image) -> Image.Image:
    """Lower resolution, a slight rotation, JPEG artefacts: the settings fixed above."""
    width = round(img.width * DEGRADE_SCALE)
    height = round(img.height * DEGRADE_SCALE)
    small = img.resize((width, height), resample=Image.Resampling.LANCZOS)
    turned = small.rotate(
        DEGRADE_ROTATE_DEG, resample=Image.Resampling.BICUBIC, expand=True, fillcolor=WHITE
    )
    buffer = io.BytesIO()
    turned.save(buffer, format="JPEG", quality=DEGRADE_JPEG_QUALITY, subsampling=DEGRADE_JPEG_SUBSAMPLING)
    buffer.seek(0)
    with Image.open(buffer) as jpeg:
        return jpeg.convert("RGB")


def png_bytes(img: Image.Image) -> bytes:
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    return buffer.getvalue()


def degradation_settings() -> dict[str, Any]:
    return {
        "order": ["generic tags, no legend", "resize", "rotate", "JPEG round trip", "PNG"],
        "scale": DEGRADE_SCALE,
        "resize_resample": "LANCZOS",
        "rotate_deg": DEGRADE_ROTATE_DEG,
        "rotate_resample": "BICUBIC",
        "rotate_expand": True,
        "jpeg_quality": DEGRADE_JPEG_QUALITY,
        "jpeg_subsampling": "4:2:0",
    }


def draw_case(source_path: Path, out_dir: Path) -> dict[str, Any]:
    """Draw both renderings of the source sheet into ``out_dir`` and write ``drawing.json``.

    Returns the record written to ``drawing.json``."""
    source_path, out_dir = Path(source_path), Path(out_dir)
    raw = source_path.read_bytes()
    try:
        source = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise SourceRefused(f"{source_path}: not a JSON file ({exc})") from exc
    check_drawing(source)
    case = source["case"]
    clean = render(source, generic=False)
    degraded = degrade(render(source, generic=True))
    out_dir.mkdir(parents=True, exist_ok=True)
    images = {}
    for kind, img, tags, legend in (
        ("clean", clean, "tag", True),
        ("degraded", degraded, "generic_tag", False),
    ):
        data = png_bytes(img)
        name = f"{case}_{kind}.png"
        (out_dir / name).write_bytes(data)
        images[kind] = {
            "file": name,
            "sha256": sha256_bytes(data),
            "size": [img.width, img.height],
            "tags": tags,
            "legend": legend,
        }
    script = Path(__file__).resolve()
    try:
        script_name = script.relative_to(REPO).as_posix()
    except ValueError:
        script_name = script.name
    record = {
        "format": DRAWING_FORMAT,
        "case": case,
        "source_sheet": {"file": source_path.name, "sha256": sha256_bytes(raw)},
        "script": {"file": script_name, "sha256": sha256_file(script)},
        "renderer": {
            "pillow": PIL.__version__,
            "font": "Pillow's own font, ImageFont.load_default(size): Aileron Regular",
        },
        "images": images,
        "degradation": degradation_settings(),
    }
    text = json.dumps(record, indent=2, ensure_ascii=False) + "\n"
    (out_dir / "drawing.json").write_text(text, encoding="utf-8", newline="\n")
    return record


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python tools/sprint/draw_oracle3.py",
        description=__doc__.split("\n", 1)[0],
        epilog="Writes <case>_clean.png, <case>_degraded.png and drawing.json. Exit codes: 0 done; 2 the source sheet was refused.",
    )
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE, help="the source sheet (default: Oracle 3's)")
    parser.add_argument("--out-dir", type=Path, default=None, help="the out folder (default: the source sheet's folder)")
    args = parser.parse_args(argv)
    out_dir = args.out_dir if args.out_dir is not None else args.source.parent
    try:
        record = draw_case(args.source, out_dir)
    except (SourceRefused, OSError) as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 2
    for kind, image in record["images"].items():
        print(f"{kind}: {out_dir / image['file']} {image['size'][0]}x{image['size'][1]} sha256 {image['sha256']}")
    print(f"drawing.json: {out_dir / 'drawing.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
