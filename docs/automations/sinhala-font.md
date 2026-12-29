# Convert legacy Sinhala fonts

Inspect legacy glyphs and build a Unicode TrueType font (`unicode.ttf`) and
WOFF2 webfont (`unicode.woff2`). Glyph assignments and OpenType rules depend on
the source font; work only with fonts whose license permits modification.

## Prerequisites

- **Specimen / inspection mode:** no external tools required.
- **Conversion mode:** requires `hb-shape` (from HarfBuzz) in `R10N_TOOLS_DIR`,
  `PATH`, `/opt/homebrew/bin`, `/usr/local/bin`, or `/usr/bin` to verify
  shaping on both the generated TrueType and WOFF2 fonts.

## 1. Inspect the legacy font

Skip both `--mapping` and `--features` to generate a glyph specimen and empty
mapping template:

```bash
r10n sinhala-font --input /path/to/SINHA-Sathara.ttf --yes
```

This creates `SINHA-Sathara-specimen/` under `--output` containing:

- `specimen.html` — glyph outlines, glyph names, legacy assignments, and
  advance widths.
- `mapping.json` — starter template for your reviewed mapping and shaping
  checks.

## 2. Record the mapping and shaping checks

Use exact glyph names from `specimen.html`.

- `cmap` maps `U+XXXX` code points to source glyph names. Space (`U+0020`) and
  dotted circle (`U+25CC`) are seeded from the source font's best cmap when
  present.
- `advance_widths` optionally overrides horizontal advances in font units.
- `checks` lists Unicode Sinhala samples and their expected visual-order glyph
  names.

Example `mapping.json`:

```json
{
  "cmap": {
    "U+0D9A": "ka",
    "U+0DC2": "sha",
    "U+0DCA": "al",
    "U+0DCF": "aa",
    "U+0DD4": "u",
    "U+0DD9": "e",
    "U+0DDC": "aa"
  },
  "advance_widths": {"u": 0},
  "checks": [
    {"text": "කු", "glyphs": ["ku"]},
    {"text": "ක්\u200dෂ", "glyphs": ["kssa"]},
    {"text": "කෙ", "glyphs": ["e", "ka"]},
    {"text": "කො", "glyphs": ["e", "ka", "aa"]}
  ]
}
```

## 3. Write OpenType rules and convert

Save your OpenType feature source as `layout.fea`:

```fea
languagesystem DFLT dflt;
languagesystem sinh dflt;

feature akhn {
    sub ka al uni200D sha by kssa;
} akhn;

feature blws {
    sub ka u by ku;
} blws;
```

Run conversion with both `--mapping` and `--features`:

```bash
r10n sinhala-font \
  --input /path/to/SINHA-Sathara.ttf \
  --mapping /path/to/mapping.json \
  --features /path/to/layout.fea \
  --output /path/to/font-exports \
  --yes
```

This creates `SINHA-Sathara-unicode/` under `--output` containing:

- `unicode.ttf` — rebuilt Unicode TrueType font
- `unicode.woff2` — WOFF2 webfont
- `font.css` — `@font-face` CSS with `unicode-range`
- `shaping.json` — recorded HarfBuzz shaping results

Both `unicode.ttf` and `unicode.woff2` are shaped with `hb-shape`. The run fails
if any shaping check mismatches or if glyph positions or clusters differ
between the TTF and WOFF2 outputs.

## Parameters

| Parameter | Short | Required | Default | Description |
|-----------|-------|----------|---------|-------------|
| `--input` | `-i` | Yes | — | Legacy static TrueType font (`.ttf`) |
| `--mapping` | — | No | — | Reviewed JSON mapping and shaping checks (paired with `--features`) |
| `--features` | — | No | — | OpenType feature source (`.fea`, paired with `--mapping`) |
| `--output` | `-o` | No | `r10n-output/sinhala-font` | Parent directory for specimen or Unicode artifacts |
| `--yes` | `-y` | No | `false` | Skip interactive confirmation |
| `--json` | — | No | `false` | Stream protocol v2 JSON Lines |

JSON input field names (`r10n run sinhala-font`): `input_file`,
`mapping_file`, `features_file`, `output_directory`.

`--mapping` and `--features` must either both be omitted (inspection mode) or
both be provided (conversion mode). If the target folder already exists, choose
another `--output` directory.

## Troubleshooting

**`hb-shape not found on PATH`:** Install HarfBuzz (for example
`brew install harfbuzz` or `apt install libharfbuzz-bin`) before running
conversion mode.

**Unknown glyph:** Copy glyph names verbatim from `specimen.html`, including
case and punctuation.

**Output already exists:** r10n refuses to overwrite an existing
`<stem>-specimen` or `<stem>-unicode` folder; specify a new `--output` path.

## Related references

- [OpenType Sinhala shaping guide](https://learn.microsoft.com/en-us/typography/script-development/sinhala)
- [Noto Sinhala sources](https://github.com/notofonts/sinhala)
