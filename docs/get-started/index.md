# Get started

r10n ships as a single native terminal binary built in Blood (`v0.0.26`). Install
the standalone binary for regular use, or build it directly from a source
checkout.

## Recommended: install the binary

The installer verifies checksums, shows download progress, and installs the
`r10n` executable:

```bash
curl -fsSL https://raw.githubusercontent.com/pruthivithejan/r10n/main/install.sh | sh
r10n
```

See [Install Binary](install-binary.md) for prerequisites, custom install paths,
building from source, and optional external tools.

## Choose an automation

Run `r10n` for the searchable picker, or open a guided form directly:

```bash
r10n contacts
r10n images
r10n --help
```

The terminal UI validates inputs and asks for confirmation before running.
Headless commands require complete inputs and `--yes`.

## Set up the terminal

```bash
r10n setup
r10n config path
```

Preferences and reusable profiles are saved in your operating system's per-user
configuration directory, never in the current project. Use the
[Terminal configuration](terminal-configuration.md) guide to set accessibility
options, output defaults, PDF profiles, and SMTP credentials.

## Explore

- [Install Binary](install-binary.md) — install the native binary or build from source
- [Run on Terminal](run-on-terminal.md) — CLI flag examples and JSON workflows
- [Native terminal UI](native-shell.md) — picker navigation, accessibility, and protocol v2 events
- [Terminal configuration](terminal-configuration.md) — edit system preferences and profiles
- [Automations](../automations/index.md) — browse all 7 automations
