# Fill PDF templates

Generate personalized PDFs from a PDF template profile and structured recipient
data.

## Overview

Template layout is saved once as a named PDF profile inside your per-user
`config.json` settings file. No project-local config JSON is required.

## Configure a profile

Start the interactive setup wizard:

```bash
r10n configure --template /path/to/template.pdf
```

Optionally pass a recipient file and profile name:

```bash
r10n configure \
  --template /path/to/template.pdf \
  --recipients /path/to/recipients.csv \
  --name conference \
  --output-directory /path/to/pdfs
```

The wizard inspects page dimensions and fields, lets you pick a font family
(`Helvetica`, `Times`, `Courier`, or `Futura`), collects field coordinates in
PDF points (origin at bottom-left), prints an ASCII layout preview, and asks
before saving the profile.

## Generate documents

Run the guided form:

```bash
r10n fill-pdfs
```

Or run noninteractively with a saved profile and recipient file:

```bash
r10n fill-pdfs \
  --config conference \
  --recipients /path/to/recipients.csv \
  --yes
```

`--config` (`-c`) is the **profile name** saved in system settings, not a path
to a JSON file.

## Parameters

| Parameter | Short | Required | Default | Description |
|-----------|-------|----------|---------|-------------|
| `--config` | `-c` | No | Active profile or `default` | Saved PDF template profile name |
| `--recipients` | `-r` | Yes | — | CSV, XLSX, or TXT recipient data |
| `--yes` | `-y` | No | `false` | Skip interactive confirmation |
| `--json` | — | No | `false` | Stream protocol v2 JSON Lines |

JSON input field names (`r10n run fill-pdfs`): `recipients_file`,
`config_profile`.

## Input data

CSV and XLSX files use a header row matching the field names in your profile.
TXT files contain one recipient name per line.

```csv
Name,Role
Alex Morgan,Speaker
Sam Lee,Organizer
```

## Output

Generated PDFs are saved to the `output_directory` configured in the selected
profile (defaulting to `r10n-output/fill-pdfs` or `<settings output_directory>/fill-pdfs`).
Each file uses a sanitized recipient name, and the summary reports generated
and failed counts.

## Troubleshooting

**Profile not found:** Create one first with
`r10n configure --template /path/to/template.pdf`. Inspect your settings path
with `r10n config path`.

**Text appears in the wrong place:** Rerun `r10n configure` with the same
`--name`, adjust coordinates in PDF points, review the ASCII preview, and save.

## See also

- [Terminal configuration](../get-started/terminal-configuration.md)
- [Send personalized email](email.md)
- [Generate contacts](contacts.md)
