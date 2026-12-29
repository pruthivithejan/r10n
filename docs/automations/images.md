# Optimize images

Compress and convert batches of images to WebP.

## Run

Use the guided terminal form:

```bash
r10n images
```

Or provide explicit paths and settings:

```bash
r10n images \
  --input /path/to/photos \
  --output /path/to/optimized \
  --quality 85 \
  --max-size 1 \
  --yes
```

The default output directory is `r10n-output/images`. Change the default output
root with `r10n setup`.

## Parameters

| Parameter | Short | Required | Default | Description |
|-----------|-------|----------|---------|-------------|
| `--input` | `-i` | Yes | — | Directory containing source images |
| `--output` | `-o` | No | `r10n-output/images` | Directory for optimized WebP images |
| `--quality` | `-q` | No | `85` | WebP quality percentage (`1`–`100`) |
| `--max-size` | `-s` | No | `1.0` | Maximum output size in megabytes (`> 0`) |
| `--prefix` | `-p` | No | `img` | Output filename prefix when `--preserve-names=false` |
| `--preserve-names` | — | No | `true` | Keep original filenames (`=true` or `=false`) |
| `--yes` | `-y` | No | `false` | Skip interactive confirmation |
| `--json` | — | No | `false` | Stream protocol v2 JSON Lines |

JSON input field names (`r10n run images`): `input_directory`,
`output_directory`, `quality`, `max_size_mb`, `prefix`, `preserve_filenames`.

## Supported formats and sizing

- **Input formats:** `.jpg`, `.jpeg`, `.png`, `.gif`, `.bmp`, `.tiff`, `.webp`
  (case-insensitive).
- **Alpha handling:** transparent regions are flattened onto white (`#ffffff`).
- **Resize limit:** images are scaled proportionally to fit within
  `1920x1080` without upscaling.
- **Encoder:** uses `cwebp` when found in `R10N_TOOLS_DIR`, `PATH`,
  `/opt/homebrew/bin`, `/usr/local/bin`, or `/usr/bin` (stepping quality down to
  meet `--max-size`). If `cwebp` is unavailable or fails, r10n falls back to its
  built-in pure-Blood WebP encoder.

## Output

Optimized `.webp` files are written to `--output`. When `--preserve-names` is
`true`, filenames keep their original stem (e.g. `photo.jpg` -> `photo.webp`);
when `false`, files are named `<prefix>_<index>.webp`. Source files are never
modified.

## Troubleshooting

**Input directory not found:** Verify the folder path or pass an absolute path
with `--input`.

**Image exceeds the target size:** Install `cwebp` for iterative quality
stepping against `--max-size`, or lower `--quality`.

## See also

- [Download website images](website-images.md)
- [Create asset video](video.md)
- [Terminal configuration](../get-started/terminal-configuration.md)
