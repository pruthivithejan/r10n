# Terminal configuration

Preferences and reusable profiles are stored in a single versioned `config.json`
file inside your operating system's per-user configuration directory. No
project-local config folder is created.

## Settings file location

r10n checks these locations in order:

1. `R10N_CONFIG_DIR` (if set and non-empty)
2. `XDG_CONFIG_HOME/r10n` (if set and non-empty)
3. `~/Library/Application Support/r10n` on macOS
4. `~/.config/r10n` on Linux and other POSIX systems

Inspect the exact path without creating any file or directory:

```bash
r10n config path
r10n status
r10n status --json
```

## Preferences and accessibility

Open the guided preference form:

```bash
r10n setup
# alias:
r10n config edit
```

You can configure:

- **Theme** — `dark` (default), `light`, or `system`
- **Accessible prompts** — linear, screen-reader-friendly prompts and static status output
- **Reduced motion** — disables animated progress indicators
- **Default output directory** — replaces the default `r10n-output` root

Leading global flags override prompt and motion settings for a single run:

```bash
r10n --accessible
r10n --no-motion
```

## Output directory

By default, generated output goes under `./r10n-output` relative to your
current working directory. Set `output_directory` in `r10n setup` to redirect
default outputs elsewhere. Explicit `--output` paths always keep the path you
pass.

## PDF profiles

Configure a PDF template interactively:

```bash
r10n configure --template /path/to/template.pdf
```

Optional flags:

- `--recipients`, `-r` — CSV, XLSX, or TXT file for field inspection and preview
- `--name` — profile name (defaults to `default`)
- `--output-directory`, `--output-dir` — directory for generated PDFs

The wizard collects coordinates in PDF points (bottom-left origin), font family
(`Helvetica`, `Times`, `Courier`, or `Futura`), prints an ASCII layout preview,
and saves the profile into `config.json`.

## SMTP profiles and credentials

Add an SMTP profile with a hidden password prompt:

```bash
r10n config add-smtp-profile work
```

Edit non-secret connection details (`smtp_server`, `smtp_port`, `email`,
`subject`, `use_tls`):

```bash
r10n config edit-smtp-profile work
```

Rotate or remove the stored credential:

```bash
r10n config set-secret work
r10n config delete-secret work
```

Passwords are never written to `config.json`, stdout, or command-line
arguments. Credential lookup checks:

1. Per-process environment variable `R10N_SMTP_<PROFILE>_PASSWORD`
   (profile name uppercased with non-alphanumeric characters replaced by `_`).
2. macOS Keychain via `/usr/bin/security` (supports get, set, and delete).
3. Linux Secret Service via `secret-tool` (supports lookup and delete; to supply
   a password on Linux or headless hosts, set `R10N_SMTP_<PROFILE>_PASSWORD`).

## Import and export

Export non-secret settings to a **new** file (refuses to overwrite an existing
file):

```bash
r10n config export /path/to/settings-backup.json
```

Import a settings document, PDF profile, or SMTP profile:

```bash
r10n config import /path/to/profile.json --profile imported
```

Add `--yes` for noninteractive imports after reviewing the file. If an imported
SMTP JSON includes a `password` field, r10n moves it to the OS credential store
instead of writing it into `config.json`.

## See also

- [Install Binary](install-binary.md)
- [Native terminal UI](native-shell.md)
- [Fill PDFs](../automations/fill-pdfs.md)
- [Email](../automations/email.md)
