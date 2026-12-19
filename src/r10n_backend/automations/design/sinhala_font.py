"""Inspect legacy Sinhala TrueType glyphs and build a checked Unicode font."""

from __future__ import annotations

import json
import re
from collections import defaultdict
from collections.abc import Callable
from html import escape
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Annotated

import uharfbuzz as hb
from fontTools import subset
from fontTools.feaLib.builder import addOpenTypeFeatures
from fontTools.feaLib.error import FeatureLibError
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont, TTLibError
from pydantic import BaseModel, ConfigDict, Field

SINHALA = range(0x0D80, 0x0E00)
JOINERS = {0x200C: "uni200C", 0x200D: "uni200D"}
SHARED_CHARACTERS = (0x0020, 0x25CC)
SUPPORTED_CODEPOINTS = set(SINHALA) | JOINERS.keys() | set(SHARED_CHARACTERS)
Progress = Callable[[int, int, str], None]


class ShapingCheck(BaseModel):
    """Expected visual-order glyph names for a Unicode Sinhala sample."""

    model_config = ConfigDict(extra="forbid")

    text: str = Field(min_length=1)
    glyphs: list[str] = Field(min_length=1)


class FontMapping(BaseModel):
    """Reviewed Unicode assignments, advance corrections, and shaping checks."""

    model_config = ConfigDict(extra="forbid", strict=True)

    cmap: dict[str, str] = Field(min_length=1)
    advance_widths: dict[str, Annotated[int, Field(ge=0, le=65535)]] = Field(default_factory=dict)
    checks: list[ShapingCheck] = Field(min_length=1)


def _write_json(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _write_specimen(font: TTFont, path: Path) -> None:
    codepoints: dict[str, set[int]] = defaultdict(set)
    for subtable in font["cmap"].tables:
        # Format 14 stores variation sequences rather than ordinary character mappings.
        if subtable.format != 14:
            for codepoint, name in subtable.cmap.items():
                codepoints[name].add(codepoint)

    glyphs = font.getGlyphSet()
    advance_widths = font["hmtx"].metrics
    with path.open("w", encoding="utf-8") as specimen:
        specimen.write(
            '<!doctype html>\n<html lang="en"><meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            "<title>Legacy font glyph specimen</title>\n<style>\n"
            ":root { color-scheme: light dark; font-family: system-ui }\n"
            "body { margin: 1.5rem }\n"
            "main { display: grid; grid-template-columns: repeat(auto-fill, minmax(10rem, 1fr));"
            " gap: .75rem }\n"
            "figure { margin: 0; border: 1px solid GrayText; border-radius: .35rem;"
            " padding: .75rem; overflow-wrap: anywhere }\n"
            ".outline { height: 5rem; display: grid; place-items: center; text-align: center }\n"
            "svg { width: 100%; height: 100%; max-height: 5rem; fill: currentColor }\n"
            "</style>\n<h1>Legacy font glyph specimen</h1>\n"
            "<p>Use the glyph names in your mapping and OpenType feature file.</p>\n<main>\n"
        )
        for glyph_id, name in enumerate(font.getGlyphOrder()):
            glyph = glyphs[name]
            bounds = BoundsPen(glyphs)
            glyph.draw(bounds)
            outline = "No outline"
            if bounds.bounds is not None:
                x_min, y_min, x_max, y_max = bounds.bounds
                padding = max(x_max - x_min, y_max - y_min, 1) * 0.08
                view_box = (
                    f"{x_min - padding:g} {-y_max - padding:g} "
                    f"{x_max - x_min + 2 * padding:g} {y_max - y_min + 2 * padding:g}"
                )
                pen = SVGPathPen(glyphs)
                glyph.draw(pen)
                outline = (
                    f'<svg role="img" aria-label="Glyph outline" viewBox="{view_box}">'
                    f'<path transform="scale(1 -1)" d="{escape(pen.getCommands())}"/></svg>'
                )
            legacy = (
                ", ".join(f"U+{cp:04X} {chr(cp)!r}" for cp in sorted(codepoints.get(name, ())))
                or "Unencoded"
            )
            specimen.write(
                f'<figure><div class="outline">{outline}</div>'
                f"<figcaption><code>{escape(name)}</code><br>{escape(legacy)}<br>"
                f"Glyph {glyph_id} · Advance {advance_widths[name][0]}</figcaption></figure>\n"
            )
        specimen.write("</main>\n</html>\n")


def _rewrite_cmap(font: TTFont, mapping: FontMapping) -> dict[int, str]:
    old_cmap = font.getBestCmap() or {}
    glyph_names = set(font.getGlyphOrder()) - {".notdef"}
    new_cmap = {cp: old_cmap[cp] for cp in SHARED_CHARACTERS if old_cmap.get(cp) in glyph_names}
    for key, name in mapping.cmap.items():
        if not re.fullmatch(r"U\+[0-9A-F]{4}", key) or int(key[2:], 16) not in SUPPORTED_CODEPOINTS:
            raise ValueError(
                f"Unsupported code point {key!r}. Use U+XXXX in the Sinhala range or a supported shared character"
            )
        if name not in glyph_names:
            raise ValueError(
                f"Mapping for {key} refers to unknown glyph {name!r}. Use the glyph names in specimen.html"
            )
        new_cmap[int(key[2:], 16)] = name
    if not any(cp in SINHALA for cp in new_cmap):
        raise ValueError("Map at least one Sinhala code point in cmap")

    # Load the original names before changing the cmap. Some legacy fonts derive them from it.
    glyf = font["glyf"]
    metrics = font["hmtx"].metrics
    for name, width in mapping.advance_widths.items():
        if name not in glyph_names:
            raise ValueError(f"Advance width refers to unknown glyph {name!r}")
        metrics[name] = (width, metrics[name][1])
    for cp, preferred_name in JOINERS.items():
        if cp in new_cmap:
            continue
        name = preferred_name
        while name in glyph_names:
            name += ".joiner"
        glyf[name] = TTGlyphPen(None).glyph()
        metrics[name] = (0, 0)
        new_cmap[cp] = name
        glyph_names.add(name)
    font.setGlyphOrder(glyf.glyphOrder)
    post = font["post"]
    post.formatType = 2.0  # ty: ignore[missing-attribute]  # Populated when the post table is read.
    post.extraNames = []
    post.mapping = {}
    FontBuilder(font=font).setupCharacterMap(new_cmap)
    font["OS/2"].recalcUnicodeRanges(font)
    if "DSIG" in font:
        del font["DSIG"]
    return new_cmap


def _shape(path: Path, checks: list[ShapingCheck]) -> list[list[dict[str, str | int]]]:
    with TTFont(path, recalcBBoxes=False, recalcTimestamp=False) as font:
        glyph_order = font.getGlyphOrder()
        cmap = font.getBestCmap() or {}
        if font.flavor == "woff2":
            font.flavor = None
            data = BytesIO()
            font.save(data)
            sfnt = data.getvalue()
        else:
            sfnt = path.read_bytes()

    # uharfbuzz exports these bindings from a compiled extension without type stubs.
    hb_font = hb.Font(hb.Face(sfnt))  # ty: ignore[missing-attribute]
    results = []
    for check in checks:
        codepoints = {ord(character) for character in check.text}
        if not codepoints.intersection(SINHALA) or not codepoints <= SUPPORTED_CODEPOINTS:
            raise ValueError(
                f"Shaping sample {check.text!r} must contain Sinhala text with supported shared characters"
            )
        missing = codepoints.difference(cmap)
        if missing:
            labels = ", ".join(f"U+{cp:04X}" for cp in sorted(missing))
            raise ValueError(
                f"Shaping sample {check.text!r} uses unmapped code points in {path.name} ({labels})"
            )
        buffer = hb.Buffer()  # ty: ignore[missing-attribute]
        buffer.add_str(check.text)
        buffer.direction = "ltr"
        buffer.script = "Sinh"
        buffer.language = "si"
        hb.shape(hb_font, buffer)  # ty: ignore[missing-attribute]
        infos = buffer.glyph_infos
        names = [glyph_order[info.codepoint] for info in infos]
        if any(info.codepoint == 0 for info in infos) or names != check.glyphs:
            raise ValueError(
                f"Shaping check failed for {check.text!r} in {path.name}. "
                f"Expected {check.glyphs!r}, got {names!r}. Check the cmap and feature rules."
            )
        results.append(
            [
                {
                    "name": name,
                    "cluster": info.cluster,
                    "x_advance": position.x_advance,
                    "y_advance": position.y_advance,
                    "x_offset": position.x_offset,
                    "y_offset": position.y_offset,
                }
                for name, info, position in zip(names, infos, buffer.glyph_positions, strict=True)
            ]
        )
    return results


def _convert(
    font: TTFont, mapping: FontMapping, features: Path, stage: Path, progress: Progress
) -> list[str]:
    codepoints = _rewrite_cmap(font, mapping)
    try:
        addOpenTypeFeatures(font, features, tables=["GDEF", "GSUB", "GPOS"])
    except FeatureLibError as error:
        raise ValueError(f"Could not compile OpenType features: {error}") from error
    progress(1, 3, "Compiled Unicode mapping and OpenType features")

    ttf = stage / "unicode.ttf"
    woff2 = stage / "unicode.woff2"
    font.save(ttf)
    options = subset.Options(flavor="woff2", glyph_names=True, layout_features=["*"])
    subsetter = subset.Subsetter(options=options)
    subsetter.populate(unicodes=codepoints)
    with subset.load_font(ttf, options) as webfont:
        subsetter.subset(webfont)
        subset.save_font(webfont, woff2, options)
    progress(2, 3, "Exported TrueType and WOFF2 fonts")

    results = _shape(ttf, mapping.checks)
    if _shape(woff2, mapping.checks) != results:
        raise ValueError("Glyph positions or clusters differ between TrueType and WOFF2")
    _write_json(
        stage / "shaping.json",
        [
            {"text": check.text, "glyphs": shaped}
            for check, shaped in zip(mapping.checks, results, strict=True)
        ],
    )
    family = font["name"].getBestFamilyName() or "Sinhala Unicode"
    css_family = re.sub(r'["\\\x00-\x1f\x7f]', lambda match: f"\\{ord(match[0]):x} ", family)
    ranges = ", ".join(f"U+{cp:04X}" for cp in sorted(codepoints))
    (stage / "font.css").write_text(
        f'@font-face {{\n  font-family: "{css_family}";\n'
        '  src: url("unicode.woff2") format("woff2");\n'
        f"  unicode-range: {ranges};\n}}\n",
        encoding="utf-8",
    )
    return ["unicode.ttf", "unicode.woff2", "font.css", "shaping.json"]


def process_sinhala_font(
    input_file: str,
    output_directory: str,
    mapping_file: str | None,
    features_file: str | None,
    progress: Progress,
) -> dict[str, bool | str | list[str]]:
    """Write a glyph specimen or compile and verify a Unicode Sinhala font.

    Args:
        input_file: Legacy static TrueType font to inspect or convert.
        output_directory: Parent directory for the new artifact folder.
        mapping_file: Reviewed JSON mapping, or None to inspect the font.
        features_file: OpenType feature source used with the mapping.
        progress: Callback receiving completed steps, total steps, and a message.

    Returns:
        The output folder and artifact paths from the completed run.

    Raises:
        ValueError: If the inputs, output target, or shaping checks are invalid.
    """
    source = Path(input_file).expanduser()
    if not source.is_file():
        raise ValueError(f"Input font does not exist: {source}")
    mapping = None
    features = None
    if (mapping_file is None) != (features_file is None):
        raise ValueError(
            "Provide both a mapping file and an OpenType feature file to convert the font"
        )
    if mapping_file is not None and features_file is not None:
        mapping_path = Path(mapping_file).expanduser()
        features = Path(features_file).expanduser()
        for path in (mapping_path, features):
            if not path.is_file():
                raise ValueError(f"Input file does not exist: {path}")
        mapping = FontMapping.model_validate_json(mapping_path.read_text(encoding="utf-8-sig"))

    suffix = "unicode" if mapping else "specimen"
    target = Path(output_directory).expanduser().resolve() / f"{source.stem}-{suffix}"
    if target.exists() or target.is_symlink():
        raise ValueError(f"Output already exists: {target}. Choose another --output directory")

    try:
        with TTFont(source, recalcTimestamp=False) as font:
            required_tables = {"glyf", "cmap", "hmtx", "name", "post", "OS/2"}
            if (
                font.flavor is not None
                or "fvar" in font
                or not required_tables.issubset(font.keys())
            ):
                raise ValueError("Choose a static TrueType (.ttf) font with glyf outlines")
            target.parent.mkdir(parents=True, exist_ok=True)
            with TemporaryDirectory(prefix=".sinhala-font-", dir=target.parent) as directory:
                stage = Path(directory) / "output"
                stage.mkdir()
                if mapping is not None and features is not None:
                    progress(0, 3, "Applying the reviewed Sinhala glyph mapping")
                    files = _convert(font, mapping, features, stage, progress)
                else:
                    progress(0, 1, "Drawing the glyph specimen")
                    _write_specimen(font, stage / "specimen.html")
                    _write_json(
                        stage / "mapping.json", {"cmap": {}, "advance_widths": {}, "checks": []}
                    )
                    files = ["specimen.html", "mapping.json"]
                stage.rename(target)
    except TTLibError as error:
        raise ValueError(f"Could not process TrueType font {source}: {error}") from error

    if mapping is not None:
        progress(3, 3, f"Passed {len(mapping.checks)} shaping checks for both fonts")
    else:
        progress(1, 1, "Glyph specimen and mapping template saved")
    return {
        "success": True,
        "output_directory": str(target),
        "files": [str(target / name) for name in files],
    }
