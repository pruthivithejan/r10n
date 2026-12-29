# Install Binary

Install the standalone native `r10n` binary, then run it directly from your
terminal. No runtime interpreter or package manager is required.

## Prerequisites

- macOS or Linux
- `curl` (for the installer script)

### Optional external tools

Most automations run natively in pure Blood. A few call system binaries when
present or required (searched in `R10N_TOOLS_DIR`, `PATH`, `/opt/homebrew/bin`,
`/usr/local/bin`, and `/usr/bin`):

| Tool | Automations | Requirement |
|------|-------------|-------------|
| `cwebp` | `images`, `website-images` | Optional; falls back to pure-Blood WebP encoding |
| `ffmpeg` | `video` | Required to encode MP4 output |
| `pdftoppm` | `video` | Required when PDF slides are included (from Poppler) |
| `hb-shape` | `sinhala-font` | Required for conversion shaping checks (from HarfBuzz) |
| `security` / `secret-tool` | `email` | OS credential store (or use `R10N_SMTP_<PROFILE>_PASSWORD`) |

## Install with curl

Quick install:

```bash
curl -fsSL https://raw.githubusercontent.com/pruthivithejan/r10n/main/install.sh | sh
```

Safer two-step install:

```bash
curl -fsSL https://raw.githubusercontent.com/pruthivithejan/r10n/main/install.sh -o install.sh
sh install.sh
```

The installer verifies the downloaded archive against `SHA256SUMS` and installs
the native `r10n` binary into `~/.local/bin/r10n` by default.

## Optional installer flags

Install a specific version:

```bash
sh install.sh --version v0.19.0
```

Install to a custom directory:

```bash
sh install.sh --install-dir "$HOME/bin"
```

## Build from source

With Blood `v0.0.26` installed:

```bash
blood build r10n.main -o ./r10n
```

To build through the repository helper script:

```bash
./setup.sh build
```

## Verify

```bash
r10n --version
r10n --help
```

Run the terminal UI:

```bash
r10n
```

The picker lets you search by automation or role, fill out a validated form,
review resolved inputs, and run the task. Direct flags such as
`r10n contacts --input numbers.txt --output contacts.vcf --yes` are handled by
the same binary. See the [Native terminal UI](native-shell.md) guide for
keyboard controls and JSON Lines output.

If `r10n` is not found, add `~/.local/bin` to your `PATH`:

```bash
export PATH="$HOME/.local/bin:$PATH"
```

Then restart your shell.

## Updating

To update to a newer release, rerun the installer script:

```bash
curl -fsSL https://raw.githubusercontent.com/pruthivithejan/r10n/main/install.sh | sh
r10n --version
```

## Troubleshooting

### Permission denied during install

Install to a writable directory such as `~/.local/bin` or pass
`--install-dir "$HOME/bin"`.

### Unsupported platform

Prebuilt binaries are published on
[GitHub Releases](https://github.com/pruthivithejan/r10n/releases). On other
POSIX platforms, build from source with Blood `v0.0.26`.

## Next steps

- [Run on Terminal](run-on-terminal.md) — CLI flag examples and scripting
- [Terminal configuration](terminal-configuration.md) — save preferences and profiles
- [Automations](../automations/index.md) — explore all 7 automations
