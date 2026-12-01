---
icon: lucide/type
---

# Legacy Sinhala fonts

Convert a legacy Sinhala TrueType font to a Unicode TrueType font and a WOFF2
webfont. Glyph assignments and layout rules depend on the original font. Work
with a font whose license permits modification and your intended use.

Open `r10n sinhala-font` or choose **Convert legacy Sinhala fonts** in the
native picker. Select the font and any conversion files, review the inputs,
and confirm. In a source checkout, use `uv run --locked r10n sinhala-font`.
With an r10n release that includes this automation, you can also use
`uvx r10n sinhala-font`.

## 1. Inspect the legacy font

```bash
r10n sinhala-font --input /path/to/SINHA-Sathara.ttf --yes
```

Open `specimen.html` in the `SINHA-Sathara-specimen` output folder. It shows
every glyph outline, its glyph name, legacy character assignments, and advance
width. Look for unencoded glyphs when identifying conjuncts and vowel forms.
Copy or edit the accompanying `mapping.json` template.

## 2. Record the mapping and shaping checks

Use the exact glyph names from the specimen. `cmap` maps `U+XXXX` code points
to source glyphs. It accepts the Sinhala block (`U+0D80–U+0DFF`), space
(`U+0020`), ZWNJ and ZWJ (`U+200C–U+200D`), and dotted circle (`U+25CC`).
Space and dotted circle are copied from the source Unicode cmap when available.
If the joiners are omitted from the map, the converter creates empty,
zero-width glyphs named `uni200C` and `uni200D`. If a name is already taken, the
converter adds `.joiner` until it finds a free name.

`advance_widths` optionally changes horizontal advances in font units. Use it
for metrics you have checked, including zero-width combining marks. `checks`
requires at least one Unicode Sinhala sample and its expected glyph names in
visual order. Include cases for pre-base vowels, split vowels, and all the
conjunct or below-base rules you want to verify.

This example assumes the glyph names shown below appear in your specimen.
For `කො`, the example maps `U+0DDC` to the same right-side glyph as `U+0DCF` so
the code point is covered by the webfont. The shaping check verifies that the
shaper produces the pre-base component, consonant, and right-side component.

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

## 3. Write the OpenType rules and convert

Save your OpenType feature source as `layout.fea`. Use GSUB for glyph
substitutions and GPOS for positioning that needs adjustment. Include any
GDEF, GSUB, and GPOS rules you want in the new font, because compilation
rebuilds those tables. This example matches the mapping above.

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

```bash
r10n sinhala-font \
  --input /path/to/SINHA-Sathara.ttf \
  --mapping /path/to/mapping.json \
  --features /path/to/layout.fea \
  --output /path/to/font-exports \
  --yes
```

The automation saves `unicode.ttf`, `unicode.woff2`, `font.css`, and
`shaping.json` under `SINHA-Sathara-unicode`. The WOFF2 subset includes the
Unicode mapping and the glyphs reachable through the layout rules. Keep
`font.css` beside `unicode.woff2` when serving the webfont. The CSS
`unicode-range` lists the code points in the exported cmap.

HarfBuzz shapes every sample using the default Sinhala features in both files.
The run fails before exporting the folder if a sequence contains a missing
glyph, differs from your expectation, or has different positions or clusters
between TTF and WOFF2. `shaping.json` records glyph names, clusters, advances,
and offsets. Use a browser or design tool to review mark placement and any
glyph combinations outside your checks.

## Parameters

| Flag | Default | Description |
|------|---------|-------------|
| `--input`, `-i` | Required | Static TrueType font with `glyf` outlines |
| `--mapping` | Omitted | UTF-8 JSON mapping and checks. Supply with `--features` to convert |
| `--features` | Omitted | OpenType feature source (`.fea`). Supply with `--mapping` to convert |
| `--output`, `-o` | `r10n-output/sinhala-font` | Parent directory for the generated folder. Respects the system output preference |
| `--yes`, `-y` | `false` | Skip confirmation. Validation still runs |
| `--json` | `false` | Stream JSON Lines with progress, results, and artifact paths |

Choose **Skip this input** for both the mapping and feature files to inspect.
No system profile or external font tools are required. The input font stays
intact. If a run's output folder already exists, choose another `--output`
directory.

## Troubleshooting

- **Unknown glyph**. Copy the names from `specimen.html`, including
  punctuation and case. Some legacy fonts have autogenerated names.
- **Shaping check failed**. Compare the reported glyphs with the expected
  sequence. Check that the font has the components used to split your vowels
  and that the feature file covers the joiner sequence in your text.
- **Marks overlap**. Review the advances in `mapping.json` and add the
  applicable GPOS anchors or positioning rules in the feature file.

## Related references

- [OpenType Sinhala shaping guide](https://learn.microsoft.com/en-us/typography/script-development/sinhala)
- [Noto Sinhala sources](https://github.com/notofonts/sinhala)
