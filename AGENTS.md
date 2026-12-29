# r10n contributor and agent guidelines

r10n is a single native terminal binary written in pure Blood (`v0.0.26`). It
ships 7 automations across Design (`images`, `website-images`, `video`,
`sinhala-font`), Documents (`fill-pdfs`), Network (`email`), and Utilities
(`contacts`).

## Preserve user changes

- Do not overwrite, restore, reset, or discard user-authored changes.
- Before editing a file, inspect its current contents and working-tree diff. Use
  narrow patches that preserve unrelated edits.
- Recheck the working tree before each write. Treat newly appearing changes as
  active user work and preserve them; if an edit conflicts, stop and ask how to
  proceed.

## Directory layout

```text
package.blood                     Blood v0.0.26 package manifest and capabilities
package.lock                      Locked Blood dependency graph
src/
  main.blood                      Entry point providing live service layers
  version.blood                   VERSION (matches package.blood) and PROTOCOL_VERSION (2)
  brand.blood                     Terminal wordmark and identity helpers
  events.blood                    Protocol v2 EventSink (Text and JsonLines layers)
  settings.blood                  Per-user config.json schema, validation, atomic writes
  secrets.blood                   SecretStore service (env override, macOS security, Linux secret-tool)
  deps.blood                      External binary lookup (R10N_TOOLS_DIR, PATH, standard bins)
  registry.blood                  Single source of truth for the 7 automations and schemas
  cli/
    router.blood                  Top-level command routing, JSON payload decode, exit codes
    options.blood                 Declarative task flag aliases and help text
    configure_cmd.blood           `r10n configure` PDF profile wizard
    settings_cmd.blood            `r10n setup` and `r10n config <action>`
    status_cmd.blood              `r10n status [--json]`
  tui/                            Picker, input forms, path picker, progress, settings UI, theme
  automations/
    images.blood                  Batch WebP optimization (optional cwebp, pure-Blood fallback)
    website_images.blood          Same-site image crawler and converter
    video.blood                   MP4 slideshow encoder (requires ffmpeg; pdftoppm for PDFs)
    sinhala_font.blood            Legacy Sinhala TTF specimen & Unicode TTF/WOFF2 builder (hb-shape)
    sinhala_font_fea.blood        OpenType feature (.fea) compiler
    sinhala_font_sfnt.blood       SFNT / WOFF2 rebuild helpers
    fill_pdfs.blood               PDF template inspection, ASCII preview, and filling
    email.blood                   SMTP delivery with MIME attachments and header sanitization
    contacts.blood                Sri Lankan phone normalization and vCard 3.0 generation
site/                             Static documentation site generator (`sh site/build.sh`)
docs/                             Pure GFM Markdown documentation and brand SVGs
.github/workflows/                CI and release workflows
setup.sh                          Contributor helper script
Justfile                          Task runner aliases
install.sh                        Checksum-verified binary installer
```

Do not add runtime dependencies on Python, Go, `uv`, `uvx`, Charm, or Zensical.
`old/` is a local, gitignored reference copy of the legacy implementation — do
not modify or import from it.

## Blood `v0.0.26` laws and workflow

Standard developer loop from the repository root:

```bash
blood check                       # type-check and verify effect/capability boundaries
blood test                        # run unit tests alongside src/ modules (*_tests.blood)
blood lint                        # static checks
blood build r10n.main -o ./r10n   # compile the native binary
sh site/build.sh                  # build the docs site from docs/
```

Guidelines:

- Keep `src/registry.blood` as the single source of truth for automation
  metadata, field types, defaults, bounds, and validation.
- Model side effects and external dependencies with Blood `service` / `layer`
  interfaces (such as `EventSink`, `SecretStore`, `SmtpTransport`,
  `VideoEncoder`, `Shaper`) so unit tests run hermetically with mock layers.
- Keep `package.blood` minimal in capabilities and grants — add only what the
  dependency actually requires.
- Keep `events.blood` JSON Lines stdout clean; diagnostics belong on stderr.
- Always run `blood check`, `blood test`, and `blood lint` before finishing a
  code change. Run `blood build r10n.main -o ./r10n` when changing CLI/runtime
  wiring or packaging.

## Settings, paths, and secrets

- Do not create, discover, or document project-local `local/`, `workspace/`,
  `configs/`, or `.env` trees for normal product use.
- Per-user settings live in `config.json` resolved in order:
  `R10N_CONFIG_DIR`, `XDG_CONFIG_HOME/r10n`,
  `~/Library/Application Support/r10n` (macOS), or `~/.config/r10n` (Linux).
- Never write SMTP passwords into `config.json`, CLI arguments, fixtures,
  stdout, or logs. Use `r10n.secrets.SecretStore` or per-process
  `R10N_SMTP_<PROFILE>_PASSWORD`.
- Default output root is `r10n-output/`. Never silently relocate explicit
  caller-supplied paths.

## External runtime tools

Resolve external tools exclusively through `r10n.deps.find_tool`:

- `cwebp` (optional for `images` and `website-images`; falls back to pure-Blood `image.webp_encode`).
- `ffmpeg` (required for `video` encoding).
- `pdftoppm` (required for `video` PDF slide rasterization).
- `hb-shape` (required for `sinhala-font` conversion shaping checks).
- `security` (macOS) / `secret-tool` (Linux) for OS credential storage.

Do not bundle heavyweight binaries like `ffmpeg` or auto-run OS package
managers during automation execution.

## Documentation

- Write all `docs/**/*.md` files in clean, pure GFM Markdown so Blood's
  `pkg/md` renders them without raw inline HTML cards, Jinja syntax, or MkDocs
  extensions (no `!!! note` admonitions, no YAML icon frontmatter).
- Use relative `.md` links between documentation pages.
- Document only shipped automations (`images`, `website-images`, `video`,
  `sinhala-font`, `fill-pdfs`, `email`, `contacts`) and verify every flag,
  default, and behavior against `src/cli/options.blood`, `src/cli/router.blood`,
  and `src/registry.blood`.
- Document `--yes` as skipping confirmation, not validation.
- Build the site with `sh site/build.sh` after documentation edits.

## Versioning and releases

Keep these two files strictly in sync on every version bump:

- `package.blood` — `version: "X.Y.Z"`
- `src/version.blood` — `pub const VERSION: str = "X.Y.Z"`

Verify with:

```bash
blood build r10n.main -o ./r10n
./r10n --version
```

Choose semantic bumps based on highest-impact shipped change: fix → patch,
feature → minor, breaking change → major. Use `<type>(<scope>): <description>`
commit messages. Never commit secrets, user data, or generated build artifacts.
