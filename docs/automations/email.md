# Send personalized email

Send personalized messages to recipients from a CSV, with optional matching PDF
attachments.

## Configure an SMTP profile

Create a named SMTP profile with a hidden password prompt:

```bash
r10n config add-smtp-profile work
```

Update non-secret server details (`smtp_server`, `smtp_port`, `email`,
`subject`, `use_tls`):

```bash
r10n config edit-smtp-profile work
```

Rotate or remove the stored credential:

```bash
r10n config set-secret work
r10n config delete-secret work
```

Passwords are never written to `config.json`. On macOS, r10n uses the Keychain
(`/usr/bin/security`). On Linux, r10n supports lookup and delete via
`secret-tool`. For headless runs or systems without keychain write support, pass
`R10N_SMTP_<PROFILE>_PASSWORD` in the process environment (for example
`R10N_SMTP_WORK_PASSWORD` for profile `work`).

## Run

Start the guided form:

```bash
r10n email
```

For noninteractive sending, verify recipients, body template, and attachments
first. `--yes` sends real email without an interactive review:

```bash
r10n email \
  --smtp-profile work \
  --recipients /path/to/recipients.csv \
  --body /path/to/message.txt \
  --attachments-dir /path/to/pdfs \
  --yes
```

`--attachments-dir` defaults to `r10n-output/fill-pdfs` and may be omitted
when sending without attachments. Attachments are matched by normalized
recipient name (for example, `Alex_Morgan.pdf` matches `Alex Morgan`).

## Parameters

| Parameter | Short | Required | Default | Description |
|-----------|-------|----------|---------|-------------|
| `--smtp-profile` | — | No | Active profile or `default` | Saved system SMTP profile name |
| `--recipients` | `-r` | Yes | — | CSV containing `Name` and `Email` columns |
| `--body` | `-b` | Yes | — | Plain-text email body template |
| `--attachments-dir` | `-d` | No | `r10n-output/fill-pdfs` | Directory containing PDF attachments (optional if default is missing) |
| `--yes` | `-y` | No | `false` | Skip interactive confirmation |
| `--json` | — | No | `false` | Stream protocol v2 JSON Lines |

JSON input field names (`r10n run email`): `smtp_profile`, `recipients_file`,
`body_file`, `attachments_directory`.

## Input files

Recipients CSV:

```csv
Name,Email
Alex Morgan,alex@example.com
Sam Lee,sam@example.com
```

Plain-text body template:

```text
Dear {name},

Your certificate is attached.

Regards,
The Team
```

The `{name}` placeholder is replaced with each recipient's name.

## Security and troubleshooting

- **Authentication failed:** Verify server settings and rotate the credential
  with `r10n config set-secret work` (or check `R10N_SMTP_WORK_PASSWORD`). Gmail
  accounts typically require an App Password.
- **Connection refused:** Check SMTP host, port (`587` or `465`), firewall
  rules, and `use_tls`.
- **Attachment not found:** Confirm filenames in `--attachments-dir` match
  normalized recipient names.
- **Always test first:** Review the recipient CSV and test against a single
  address before running a bulk send with `--yes`.

## See also

- [Terminal configuration](../get-started/terminal-configuration.md)
- [Fill PDF templates](fill-pdfs.md)
- [Generate contacts](contacts.md)
