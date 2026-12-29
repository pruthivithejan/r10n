# Download website images

Crawl a website and save converted image assets organized by page.

## Run

Use the guided form:

```bash
r10n website-images
```

Or provide a URL and options:

```bash
r10n website-images \
  --url https://example.com/gallery \
  --output /path/to/downloaded \
  --format webp \
  --max-pages 10 \
  --yes
```

The default output directory is `r10n-output/website-images`. Change the
default output root with `r10n setup`.

## Parameters

| Parameter | Short | Required | Default | Description |
|-----------|-------|----------|---------|-------------|
| `--url` | `-u` | Yes | — | Starting website URL to crawl |
| `--output` | `-o` | No | `r10n-output/website-images` | Directory for downloaded images |
| `--format` | `-f` | No | `webp` | Converted image format: `webp`, `jpg`, or `png` (`jpeg` maps to `jpg`) |
| `--quality` | `-q` | No | `85` | JPG/WebP quality percentage (`1`–`100`) |
| `--timeout` | — | No | `5` | Request timeout in seconds (`>= 1`) |
| `--max-pages` | — | No | `50` | Maximum same-site pages to crawl; `0` means unlimited (capped at 500) |
| `--yes` | `-y` | No | `false` | Skip interactive confirmation |
| `--json` | — | No | `false` | Stream protocol v2 JSON Lines |

JSON input field names (`r10n run website-images`): `url`, `output_directory`,
`output_format`, `quality`, `timeout`, `max_pages`.

## Behavior

- Crawling stays within the starting site and skips non-page extensions and
  `mailto:`, `tel:`, `data:`, `blob:`, and `javascript:` links.
- When converting to `webp`, r10n uses `cwebp` if installed and falls back to
  pure-Blood WebP encoding otherwise.
- Always review the target URL and `--max-pages` limit before scanning large
  sites.

## Output

Converted images are saved under page-specific subdirectories inside `--output`.
The completion summary reports pages scanned, images found, downloaded count,
and failures.

## Troubleshooting

**No images found:** Confirm the URL, network access, and whether images are
rendered client-side by JavaScript rather than present in the HTML response.

**Request timeout:** Raise `--timeout` for slower hosts or lower `--max-pages`.

## See also

- [Optimize images](images.md)
- [Create asset video](video.md)
- [Terminal configuration](../get-started/terminal-configuration.md)
