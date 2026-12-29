# Automations

r10n ships 7 built-in automations organized by role. Select any guide below for
parameters, formats, examples, and troubleshooting.

## Design

Visual assets, media processing, and typography.

| Automation | Command | Description |
|------------|---------|-------------|
| [Optimize images](images.md) | `r10n images` | Compress and convert batches of images to WebP |
| [Download website images](website-images.md) | `r10n website-images` | Crawl a website and save converted image assets by page |
| [Create asset video](video.md) | `r10n video` | Turn images and PDF pages into a short MP4 |
| [Convert legacy Sinhala fonts](sinhala-font.md) | `r10n sinhala-font` | Inspect legacy glyphs and build a Unicode TrueType font and WOFF2 webfont |

## Documents

PDF template filling.

| Automation | Command | Description |
|------------|---------|-------------|
| [Fill PDF templates](fill-pdfs.md) | `r10n fill-pdfs` | Generate personalized PDFs from structured recipient data |

## Network

Personalized email delivery.

| Automation | Command | Description |
|------------|---------|-------------|
| [Send personalized email](email.md) | `r10n email` | Send personalized messages with matching PDF attachments |

## Utilities

Everyday data helpers.

| Automation | Command | Description |
|------------|---------|-------------|
| [Generate contacts](contacts.md) | `r10n contacts` | Create a VCF contact list from phone numbers |

## Run any automation

Open the searchable picker with `r10n`, run a guided form with
`r10n <automation>`, or pass explicit flags with `--yes` for noninteractive
use:

```bash
# Generate contacts
r10n contacts --input /path/to/numbers.txt --output /path/to/contacts.vcf --yes

# Optimize images
r10n images --input /path/to/photos --output /path/to/optimized --yes

# List all registered automations (human-readable or JSON)
r10n list
r10n list --json
```

See [Get started](../get-started/index.md) to install or build r10n, and
[Run on Terminal](../get-started/run-on-terminal.md) for JSON input and event
streaming.
