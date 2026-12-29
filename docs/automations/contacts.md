# Generate contacts

Create a VCF (vCard 3.0) contact list from a text file of phone numbers.

## Run

Use the guided form:

```bash
r10n contacts
```

Or pass explicit flags for noninteractive use:

```bash
r10n contacts \
  --input /path/to/numbers.txt \
  --prefix Customer \
  --output /path/to/customers.vcf \
  --yes
```

The default output file is `r10n-output/contacts.vcf`. Change the default
output root with `r10n setup`.

## Parameters

| Parameter | Short | Required | Default | Description |
|-----------|-------|----------|---------|-------------|
| `--input` | `-i` | Yes | — | Text file containing one phone number per line |
| `--output` | `-o` | No | `r10n-output/contacts.vcf` | VCF file to create |
| `--prefix` | `-p` | No | `Contact` | Contact name prefix |
| `--yes` | `-y` | No | `false` | Skip interactive confirmation |
| `--json` | — | No | `false` | Stream protocol v2 JSON Lines |

JSON input field names (`r10n run contacts`): `input_file`, `output_file`,
`prefix`.

## Input format

Put one Sri Lankan phone number per line (comma-separated entries take the first
valid number on that line). Non-digit characters and leading `0`s are stripped
before normalizing to `+94XXXXXXXXX` (9 digits after `+94`).

```text
0771234567
+94791234567
94761234567
```

## Output

Writes a standard vCard 3.0 file ready for import into phones, Gmail, Outlook,
and other address books:

```vcf
BEGIN:VCARD
VERSION:3.0
FN:Customer 1
TEL;TYPE=CELL:+94771234567
END:VCARD
```

The summary reports total lines processed, valid contacts written, duplicates
removed, and invalid entries.

## Troubleshooting

**Input file not found:** Verify the path or pass an absolute path with
`--input`.

**Invalid phone number:** Ensure entries normalize to `+94` followed by exactly
9 digits (for example `0771234567`, `94771234567`, or `+94771234567`).

**Output permission error:** Pick a writable path with `--output` or update the
default output directory in `r10n setup`.

## See also

- [Terminal configuration](../get-started/terminal-configuration.md)
- [Send personalized email](email.md)
- [Get started](../get-started/index.md)
