<img src="docs/assets/brand/r10n.svg" width="220" alt="r10n — solid block wordmark">

**Routine automation in a single native, accessible terminal binary.**

[![Blood](https://img.shields.io/badge/Blood-0.0.26-b91c1c.svg)](https://github.com/pruthivithejan/r10n)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE.md)

r10n is written in pure Blood (`v0.0.26`). It compiles to a single native
executable with zero runtime interpreters or package managers and ships 7
automations across Design (`images`, `website-images`, `video`,
`sinhala-font`), Documents (`fill-pdfs`), Network (`email`), and Utilities
(`contacts`).

## Run locally

Work from the repository root with Blood `v0.0.26` installed.

### Helper script and Justfile

```bash
./setup.sh check     # check, lint, test, docs site build
./setup.sh test      # blood test
./setup.sh build     # compile ./r10n
./setup.sh docs      # build documentation site (sh site/build.sh)
./setup.sh serve     # build and serve the website at http://localhost:8000
```

If `just` is installed, the same entry points are available via `Justfile`
(`just check`, `just test`, `just lint`, `just build`, `just docs`, `just serve`).

### Website and docs

The website and documentation site are built in pure Blood under `site/`
(using pinned `anomalyco/blood-web` and `pkg/md`):

```bash
./setup.sh serve             # build and preview locally at http://localhost:8000 (or `just serve`)
sh site/build.sh             # one-off build into site/dist/ (runs check + site_tests.blood)
BASE_PATH=/r10n sh site/build.sh   # subpath build matching GitHub Pages
```

On the first run, `site/build.sh` fetches the pinned `blood-web` commit into
`site/.blood-web/`. Set `SKIP_TESTS=1` to skip the generator's unit tests or
`BLOOD_WEB_DIR` to point at a local `blood-web` checkout.

### Direct Blood commands

```bash
blood check
blood test
blood lint
blood build r10n.main -o ./r10n
sh site/build.sh
```

Run the compiled binary directly:

```bash
./r10n              # searchable automation picker
./r10n list         # grouped catalog
./r10n contacts     # guided input form
```

## Install

Install the standalone native binary with checksum verification:

```bash
curl -fsSL https://raw.githubusercontent.com/pruthivithejan/r10n/main/install.sh | sh
r10n
```

To build from source instead, run `blood build r10n.main -o ./r10n`.

### Optional external tools

r10n discovers external executables in `R10N_TOOLS_DIR`, `PATH`,
`/opt/homebrew/bin`, `/usr/local/bin`, and `/usr/bin`:

- `cwebp` — optional for `images` and `website-images` (falls back to pure-Blood WebP encoding).
- `ffmpeg` — required by `video` to encode MP4 output.
- `pdftoppm` (Poppler) — required by `video` when PDF slides are included.
- `hb-shape` (HarfBuzz) — required by `sinhala-font` in conversion mode for shaping verification.
- OS keychain (`security` on macOS, `secret-tool` on Linux for lookup/delete) or per-process `R10N_SMTP_<PROFILE>_PASSWORD` for `email`.

## Use

Run `r10n` to open the searchable automation picker, or launch any task
directly:

```bash
r10n images
r10n website-images --url https://example.com --yes
r10n video --input ./brand-export --yes
r10n sinhala-font --input ./font.ttf --yes
r10n fill-pdfs --config conference --recipients ./people.csv --yes
r10n email --smtp-profile work --recipients ./people.csv --body ./msg.txt --yes
r10n contacts --input ./numbers.txt --output ./contacts.vcf --yes
r10n list --json
```

Interactive forms validate inputs and confirm before executing. `r10n --help`
and `r10n <automation> --help` list supported flags. Noninteractive runs
require complete inputs and `--yes` (`-y`), which skips confirmation — not
validation.

Use `r10n --accessible` for linear prompts and static progress, or
`r10n --no-motion` to disable animated indicators. Both flags must appear before
the subcommand.

## Configuration and outputs

```bash
r10n setup
r10n config path
r10n configure --template /path/to/template.pdf
r10n config add-smtp-profile work
r10n status
```

Settings and named profiles live in `config.json` inside your OS per-user
config directory (`R10N_CONFIG_DIR`, `XDG_CONFIG_HOME/r10n`,
`~/Library/Application Support/r10n` on macOS, or `~/.config/r10n` on Linux).
SMTP passwords are never written to `config.json`; use the OS credential store
or `R10N_SMTP_<PROFILE>_PASSWORD`.

By default, generated outputs go under `./r10n-output` relative to your
working directory (change it in `r10n setup`). Explicit `--output` paths are
used as given.

## Documentation

- [Get started](docs/get-started/index.md)
- [Install Binary](docs/get-started/install-binary.md)
- [Run on Terminal](docs/get-started/run-on-terminal.md)
- [Native terminal UI](docs/get-started/native-shell.md)
- [Terminal configuration](docs/get-started/terminal-configuration.md)
- [Automations](docs/automations/index.md)
- [Contributor guidelines](AGENTS.md)

MIT — see [LICENSE.md](LICENSE.md). By [Pruthivi Thejan](https://github.com/pruthivithejan).
