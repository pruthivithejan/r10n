"""Exercise font inspection and conversion through the registered worker."""

import json
from pathlib import Path

import pytest
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

from r10n_backend.worker import run_automation


@pytest.fixture
def font_job(tmp_path: Path) -> dict[str, str]:
    """Create a legacy font with unencoded ligatures and a reviewed test map."""
    source = tmp_path / "legacy.ttf"
    builder = FontBuilder(1000, isTTF=True)
    order = [".notdef", "space", "ka", "sha", "al", "u", "e", "aa", "au", "ku", "kssa", "unused"]
    builder.setupGlyphOrder(order)
    builder.setupCharacterMap(
        {32: "space", 97: "aa", 100: "al", 102: "e", 108: "ka", 117: "u", 120: "sha"}
    )
    glyphs = {}
    for index, name in enumerate(order):
        pen = TTGlyphPen(None)
        if name not in {".notdef", "space"}:
            pen.moveTo((0, 0))
            pen.lineTo((110 + 12 * index, 0))
            pen.lineTo((0, 300))
            pen.closePath()
        glyphs[name] = pen.glyph()
    builder.setupGlyf(glyphs)
    builder.setupHorizontalMetrics(dict.fromkeys(order, (500, 0)))
    builder.setupHorizontalHeader(ascent=800, descent=-200)
    builder.setupNameTable({"familyName": "Sinhala Test", "styleName": "Regular"})
    builder.setupOS2()
    builder.setupPost()
    builder.save(source)

    mapping = tmp_path / "mapping.json"
    mapping.write_text(
        json.dumps(
            {
                "cmap": {
                    "U+0D9A": "ka",
                    "U+0DC2": "sha",
                    "U+0DCA": "al",
                    "U+0DD4": "u",
                    "U+0DD9": "e",
                    "U+0DCF": "aa",
                    "U+0DDC": "aa",
                    "U+0DDD": "aa",
                    "U+0DDE": "au",
                    "U+0DDF": "au",
                },
                "advance_widths": {"u": 0},
                "checks": [
                    {"text": "කු", "glyphs": ["ku"]},
                    {"text": "ක්\u200dෂ", "glyphs": ["kssa"]},
                    {"text": "කෙ", "glyphs": ["e", "ka"]},
                    {"text": "කො", "glyphs": ["e", "ka", "aa"]},
                    {"text": "කෝ", "glyphs": ["e", "ka", "aa", "al"]},
                    {"text": "කෞ", "glyphs": ["e", "ka", "au"]},
                    {"text": "ෂු", "glyphs": ["sha", "u"]},
                ],
            }
        ),
        encoding="utf-8",
    )
    features = tmp_path / "layout.fea"
    features.write_text(
        "languagesystem DFLT dflt;\nlanguagesystem sinh dflt;\n"
        "feature akhn { sub ka al uni200D sha by kssa; } akhn;\n"
        "feature blws { sub ka u by ku; } blws;\n"
        "markClass u <anchor 10 20> @below;\n"
        "feature mark { pos base sha <anchor 410 250> mark @below; } mark;\n",
        encoding="utf-8",
    )
    return {
        "input_file": str(source),
        "output_directory": str(tmp_path / "export"),
        "mapping_file": str(mapping),
        "features_file": str(features),
    }


def test_specimen_draws_encoded_and_unencoded_glyphs(font_job: dict[str, str]) -> None:
    """Inspecting the font produces usable outline and mapping artifacts."""
    events = []
    result = run_automation(
        "sinhala-font",
        {key: font_job[key] for key in ("input_file", "output_directory")},
        events.append,
    )
    folder = Path(result["output_directory"])
    html = (folder / "specimen.html").read_text(encoding="utf-8")
    assert "<code>ka</code><br>U+006C" in html
    assert "<code>kssa</code><br>Unencoded" in html
    assert html.count("<path ") == 10
    assert json.loads((folder / "mapping.json").read_text()) == {
        "cmap": {},
        "advance_widths": {},
        "checks": [],
    }
    assert {Path(event["path"]).name for event in events if event["type"] == "artifact"} == {
        "specimen.html",
        "mapping.json",
    }


def test_conversion_exports_both_checked_fonts(font_job: dict[str, str]) -> None:
    """Both exports retain Unicode coverage and the tested layout rules."""
    source = Path(font_job["input_file"])
    original = source.read_bytes()
    result = run_automation("sinhala-font", font_job, lambda _event: None)
    folder = Path(result["output_directory"])
    for filename, flavor in (("unicode.ttf", None), ("unicode.woff2", "woff2")):
        with TTFont(folder / filename) as font:
            cmap = font.getBestCmap()
            assert cmap is not None
            assert font.flavor == flavor
            assert cmap[0x0D9A] == "ka"
            assert cmap[0x0DDC] == "aa"
            assert 0x006C not in cmap
            assert font["hmtx"].metrics[cmap[0x200D]][0] == 0
            assert font["hmtx"].metrics["u"][0] == 0
            assert "kssa" in font.getGlyphOrder()
            assert ("unused" in font.getGlyphOrder()) is (flavor is None)
    shaped = json.loads((folder / "shaping.json").read_text())
    assert [[glyph["name"] for glyph in case["glyphs"]] for case in shaped] == [
        ["ku"],
        ["kssa"],
        ["e", "ka"],
        ["e", "ka", "aa"],
        ["e", "ka", "aa", "al"],
        ["e", "ka", "au"],
        ["sha", "u"],
    ]
    mark = shaped[-1]["glyphs"][-1]
    assert (mark["x_advance"], mark["x_offset"], mark["y_offset"]) == (0, -100, 230)
    assert "U+0DDC" in (folder / "font.css").read_text()
    assert source.read_bytes() == original


def test_failed_check_leaves_no_font_and_can_be_retried(font_job: dict[str, str]) -> None:
    """An incorrect expected sequence fails without publishing partial output."""
    mapping = Path(font_job["mapping_file"])
    original = mapping.read_text()
    payload = json.loads(original)
    payload["checks"][0]["glyphs"] = ["ka", "u"]
    mapping.write_text(json.dumps(payload))
    with pytest.raises(ValueError, match="Shaping check failed"):
        run_automation("sinhala-font", font_job, lambda _event: None)
    assert not list(Path(font_job["output_directory"]).iterdir())
    mapping.write_text(original)
    result = run_automation("sinhala-font", font_job, lambda _event: None)
    with pytest.raises(ValueError, match="Output already exists"):
        run_automation("sinhala-font", font_job, lambda _event: None)
    assert (Path(result["output_directory"]) / "unicode.woff2").is_file()


@pytest.mark.parametrize(
    ("overrides", "error"),
    [
        ({"features_file": None}, "Provide both"),
        ({"input_file": "missing.ttf"}, "Input font does not exist"),
        ({"mapping_file": "missing.json"}, "Input file does not exist"),
        ({"input_file": ""}, "at least 1 character"),
    ],
)
def test_invalid_inputs_create_no_artifacts(
    font_job: dict[str, str], overrides: dict[str, str | None], error: str
) -> None:
    """Reject invalid paths and incomplete conversion inputs before exporting."""
    with pytest.raises(ValueError, match=error):
        run_automation("sinhala-font", {**font_job, **overrides}, lambda _event: None)
    assert not Path(font_job["output_directory"]).exists()
