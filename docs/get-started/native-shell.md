# Native terminal UI

`r10n` is a single native Blood binary with an integrated terminal UI,
validated input forms, CLI flag routing, and JSON Lines event streaming. All
interactive and headless paths share the same registry schema in
`src/registry.blood`.

## Navigate and run

Open the searchable automation picker:

```bash
r10n
# or explicitly:
r10n tui
```

Automations are grouped by role (**Design**, **Documents**, **Network**,
**Utilities**). Search by automation ID, title, description, or role, then press
Enter to open its input form.

For file and directory fields, the interactive picker opens at your current
working directory and filters file inputs by supported extensions. Output fields
accept new filenames and directories. Every task shows a summary of resolved
inputs and asks for confirmation before executing.

Run a guided form directly by naming the automation, or pass flags to skip the
form:

```bash
r10n contacts
r10n contacts --input /path/to/numbers.txt --output /path/to/contacts.vcf --yes
r10n list --json
```

Headless runs require complete inputs and `--yes` (`-y`). `--yes` skips
confirmation, not validation. Use `r10n list` for the grouped catalog or
`r10n list --json` for the machine-readable schema.

## Accessible prompts and motion

Save persistent preferences with `r10n setup`, or override them for one run
using leading global flags:

```bash
r10n --accessible contacts
r10n --no-motion contacts
```

- `--accessible` switches to linear, screen-reader-friendly prompts and static
  text status output.
- `--no-motion` keeps the standard form layout while disabling animated
  progress indicators.

Both global flags must appear before the subcommand name. Status output stays
readable without color.

## System settings and profiles

```bash
r10n config path
r10n config edit
r10n configure --template /path/to/template.pdf
r10n config add-smtp-profile work
r10n status
```

Settings, PDF profiles, and non-secret SMTP profile fields live in the OS
per-user config directory. SMTP passwords are kept in the OS credential store or
supplied per process via `R10N_SMTP_<PROFILE>_PASSWORD`. No project-local
configuration directory is created.

See [Terminal configuration](terminal-configuration.md) for details.

## JSON Lines and JSON input

Use registry field names (not CLI flag aliases) in JSON payloads:

```bash
r10n run contacts \
  --input-json '{"input_file":"/path/to/numbers.txt","output_file":"/path/to/contacts.vcf"}' \
  --json --yes
```

`--input-file PATH` reads a JSON object from a file (up to 8 MiB);
`--input-file -` reads stdin.

In `--json` mode, stdout streams protocol v2 JSON Lines events:

- `hello`
- `started`
- `progress`
- `log`
- `artifact`
- `completed`
- `error`
- `cancelled`

Diagnostics stay on stderr. Exit codes:

| Code | Meaning |
|------|---------|
| `0` | Success (or interactive cancellation) |
| `1` | Execution or I/O failure |
| `2` | CLI usage, missing input, or validation error |

## Contributor development

From a source checkout with Blood `v0.0.26`:

```bash
blood check
blood test
blood lint
blood build r10n.main -o ./r10n
sh site/build.sh
```

See [AGENTS.md](https://github.com/pruthivithejan/r10n/blob/main/AGENTS.md) for
the full directory layout and repository guidelines.
