# Create asset video

Turn images and PDF pages into a short MP4.

## Prerequisites

- `ffmpeg` — required to encode the H.264 MP4 output.
- `pdftoppm` (from Poppler) — required when your input includes PDF files.

r10n searches for both executables in `R10N_TOOLS_DIR`, `PATH`,
`/opt/homebrew/bin`, `/usr/local/bin`, and `/usr/bin`. They are not bundled or
installed automatically.

## Run

Open the guided form:

```bash
r10n video
```

Or pass the folder and slide order directly:

```bash
r10n video \
  --input /path/to/brand-export \
  --order "cover.png;guidelines.pdf:1-3;logo.png" \
  --yes
```

Quote `--order` when it contains semicolons so your shell does not split the
command. Each slide defaults to `0.5` seconds at `30` fps and `1920x1080`
(`16:9`).

Keep PDF pages in a custom order:

```bash
r10n video \
  --input /path/to/brand-export \
  --order "guidelines.pdf:1,2,5,7,13,19,21-23,26" \
  --output /path/to/reel.mp4 \
  --yes
```

## Order syntax

References can be 1-based indices from the scanned asset list, relative paths,
or unique filenames:

| Reference | Meaning |
|-----------|---------|
| `3` | Third asset in the scanned list |
| `logo.png` | Image by filename |
| `brand.pdf` | Every page of a PDF |
| `brand.pdf:1-3` | Pages 1 through 3 |
| `brand.pdf:1,4,6-8` | Pages 1, 4, and 6 through 8 |
| `brand.pdf:all` | Every page of that PDF |

Separate references with semicolons (or commas when no PDF page ranges are
used). Omit `--order` to include every image and PDF page in filename order.

## Parameters

| Parameter | Short | Required | Default | Description |
|-----------|-------|----------|---------|-------------|
| `--input` | `-i` | Yes | — | Folder containing images and PDFs |
| `--output` | `-o` | No | `r10n-output/video/asset-video.mp4` | MP4 file to create |
| `--order` | — | No | All assets | Optional slide order and PDF page selection |
| `--duration` | `-d` | No | `0.5` | Seconds each slide is visible (`> 0`, `<= 60`) |
| `--fps` | — | No | `30` | Video frame rate (`1`–`60`) |
| `--aspect` | — | No | `16:9` | Output aspect ratio: `9:16`, `1:1`, `4:5`, or `16:9` |
| `--size` | — | No | — | Optional `WIDTHxHEIGHT` override (e.g. `1920x1080`) |
| `--fit` | — | No | `contain` | `contain` (fit full asset) or `cover` (crop to fill) |
| `--background` | `-b` | No | `#ffffff` | Background color for `contain` mode |
| `--fade` | — | No | `0.0` | Crossfade duration in seconds (`0`–`5`) |
| `--crf` | — | No | `18` | H.264 quality (`0`–`51`; lower is better) |
| `--recursive` | `-r` | No | `false` | Include images and PDFs in subfolders |
| `--yes` | `-y` | No | `false` | Skip interactive confirmation |
| `--json` | — | No | `false` | Stream protocol v2 JSON Lines |

JSON input field names (`r10n run video`): `input_directory`, `output_file`,
`order`, `duration`, `fps`, `aspect`, `size`, `fit`, `background`, `fade`,
`crf`, `recursive`.

## Examples

Portrait reel:

```bash
r10n video --input ./export --aspect 9:16 --yes
```

Square feed video cropped to fill:

```bash
r10n video \
  --input ./assets \
  --aspect 1:1 \
  --fit cover \
  --background "#0f0f0f" \
  --fade 0.1 \
  --yes
```

Include subfolders:

```bash
r10n video --input ./campaign --recursive --yes
```

## Input and output

- **Supported images:** PNG, JPG/JPEG, WebP, GIF, BMP, TIFF/TIF.
- **PDFs:** rasterized per selected page via `pdftoppm`.
- **Hidden files:** entries beginning with `.` are skipped.
- **Output format:** MP4 (H.264, `yuv420p`), even pixel dimensions.

Aspect presets:

| `--aspect` | Resolution |
|------------|------------|
| `16:9` | `1920x1080` |
| `9:16` | `1080x1920` |
| `1:1` | `1080x1080` |
| `4:5` | `1080x1350` |

## Troubleshooting

**`ffmpeg not found in PATH or standard tool directories`:** Install `ffmpeg`
with your OS package manager (for example `brew install ffmpeg` or
`apt install ffmpeg`) and rerun.

**`pdftoppm not found; install poppler to render PDF slides`:** Install Poppler
(`brew install poppler` or `apt install poppler-utils`) when rendering PDFs.

**PDF pages are cropped:** `--fit cover` crops to fill the frame. Use
`--fit contain` (the default) to keep every page visible.

## See also

- [Optimize images](images.md)
- [Fill PDF templates](fill-pdfs.md)
- [Terminal configuration](../get-started/terminal-configuration.md)
