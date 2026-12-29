# Run on Terminal

Run `r10n` directly from any shell — interactively through the picker and
guided forms, or noninteractively with CLI flags and JSON payloads.

## Commands

```bash
r10n                       # open the searchable automation picker
r10n tui                   # same as bare r10n
r10n <automation>          # open a guided input form
r10n <automation> [flags]  # run using CLI flags
r10n list [--json]         # list the 7 registered automations
r10n run <automation>      # run using --input-json or --input-file
r10n configure             # create or update a PDF template profile
r10n setup                 # edit per-user terminal preferences
r10n config <action>       # manage settings, profiles, and SMTP secrets
r10n status [--json]       # report settings path and profile counts
r10n --version             # print version
r10n --help                # print top-level help
```

Prefix any command with `--accessible` or `--no-motion` to override prompt
style or animation for that invocation.

## CLI flag examples

For noninteractive execution (scripts, pipes, CI), supply all required flags
and `--yes` (`-y`). `--yes` skips confirmation, not validation.

### Contacts

```bash
r10n contacts \
  --input /path/to/numbers.txt \
  --prefix Customer \
  --output /path/to/customers.vcf \
  --yes
```

Input text contains one phone number per line:

```text
0771234567
+94777654321
```

### Images

```bash
r10n images \
  --input /path/to/photos \
  --output /path/to/optimized \
  --quality 85 \
  --yes
```

### Website images

```bash
r10n website-images \
  --url https://example.com/gallery \
  --output /path/to/downloaded \
  --format webp \
  --max-pages 10 \
  --yes
```

### Video

```bash
r10n video \
  --input /path/to/brand-export \
  --order "cover.png;guidelines.pdf:1-3;logo.png" \
  --output /path/to/reel.mp4 \
  --yes
```

### Sinhala font

```bash
# Inspect legacy font and generate specimen + mapping template
r10n sinhala-font --input /path/to/font.ttf --yes

# Convert to Unicode TTF + WOFF2 using reviewed mapping and features
r10n sinhala-font \
  --input /path/to/font.ttf \
  --mapping /path/to/mapping.json \
  --features /path/to/layout.fea \
  --yes
```

### Fill PDFs

```bash
r10n fill-pdfs \
  --config conference \
  --recipients /path/to/participants.csv \
  --yes
```

Create a named profile first with `r10n configure --template /path/to/template.pdf`.
See [Terminal configuration](terminal-configuration.md) and
[Fill PDFs](../automations/fill-pdfs.md).

### Email

```bash
r10n email \
  --smtp-profile work \
  --recipients /path/to/recipients.csv \
  --body /path/to/message.txt \
  --attachments-dir /path/to/attachments \
  --yes
```

`--yes` sends real email. Review recipients, credentials, and body text before
unattended runs.

## JSON workflows

```bash
r10n list --json
r10n run contacts \
  --input-json '{"input_file":"/path/to/numbers.txt","output_file":"/path/to/contacts.vcf"}' \
  --json --yes
```

Registry field names — not CLI flag aliases — are used in JSON input.
`--input-file PATH` reads a JSON object from a file (max 8 MiB);
`--input-file -` reads stdin. See [Native terminal UI](native-shell.md) for
protocol v2 events and exit codes.

## Tips and troubleshooting

- Use absolute paths outside your working directory; relative paths resolve
  against the current directory.
- Run `r10n <automation> --help` to see all supported flags for that task.
- Missing input files are never synthesized or downloaded automatically.
- Optional tools are searched in `R10N_TOOLS_DIR`, `PATH`, `/opt/homebrew/bin`,
  `/usr/local/bin`, and `/usr/bin`.
- Check `r10n status` or `r10n config path` to confirm which settings file is
  loaded.

## See also

- [Install Binary](install-binary.md)
- [Native terminal UI](native-shell.md)
- [Terminal configuration](terminal-configuration.md)
- [Automations](../automations/index.md)
