#!/usr/bin/env bash
# Developer entrypoint for r10n (pure Blood v0.0.26).
set -euo pipefail

cd "$(dirname "$0")"

resolve_blood() {
  if command -v blood >/dev/null 2>&1; then
    BLOOD_BIN="$(command -v blood)"
  elif [ -x "$HOME/.blood/bin/blood" ]; then
    export PATH="$HOME/.blood/bin:$PATH"
    BLOOD_BIN="$HOME/.blood/bin/blood"
  else
    BLOOD_BIN=""
  fi
}

require_blood() {
  resolve_blood
  if [ -z "$BLOOD_BIN" ]; then
    echo "blood compiler not found on PATH or at \$HOME/.blood/bin/blood." >&2
    echo "Install it with: curl -fsSL https://blood-lang.org/install.sh | sh" >&2
    exit 1
  fi
}

parse_versions() {
  if [ ! -f package.blood ]; then
    echo "Missing package.blood" >&2
    return 1
  fi
  if [ ! -f src/version.blood ]; then
    echo "Missing src/version.blood" >&2
    return 1
  fi

  PKG_VERSION="$(awk '
    match($0, /^[[:space:]]*version:[[:space:]]*"[^"]+"/) {
      s = substr($0, RSTART, RLENGTH)
      sub(/^[^"]*"/, "", s)
      sub(/".*/, "", s)
      print s
      exit
    }
  ' package.blood)"

  SRC_VERSION="$(awk '
    match($0, /^[[:space:]]*(pub[[:space:]]+)?const[[:space:]]+VERSION:[[:space:]]*str[[:space:]]*=[[:space:]]*"[^"]+"/) {
      s = substr($0, RSTART, RLENGTH)
      sub(/^[^"]*"/, "", s)
      sub(/".*/, "", s)
      print s
      exit
    }
  ' src/version.blood)"

  if [ -z "$PKG_VERSION" ]; then
    echo "Could not parse version: \"...\" from package.blood" >&2
    return 1
  fi
  if [ -z "$SRC_VERSION" ]; then
    echo "Could not parse VERSION: str = \"...\" from src/version.blood" >&2
    return 1
  fi
  if [ "$PKG_VERSION" != "$SRC_VERSION" ]; then
    echo "Version mismatch: package.blood=$PKG_VERSION src/version.blood=$SRC_VERSION" >&2
    return 1
  fi
}

cmd_setup() {
  require_blood
  "$BLOOD_BIN" --version
  "$BLOOD_BIN" pkg fetch
  echo "Ready. Run: ./setup.sh run -- --help"
}

cmd_version() {
  parse_versions
  echo "package.blood: $PKG_VERSION"
  echo "src/version.blood: $SRC_VERSION"
}

cmd_check() {
  require_blood
  cmd_version
  "$BLOOD_BIN" check
  "$BLOOD_BIN" test
  "$BLOOD_BIN" lint
  sh site/build.sh
}

cmd_build() {
  require_blood
  parse_versions

  local os_name arch_name platform_id asset
  os_name="$(uname -s)"
  arch_name="$(uname -m)"
  case "${os_name} ${arch_name}" in
    "Linux x86_64")
      platform_id="linux-x86_64"
      ;;
    "Linux aarch64"|"Linux arm64")
      platform_id="linux-arm64"
      ;;
    "Darwin arm64")
      platform_id="macos-arm64"
      ;;
    *)
      echo "Unsupported build platform: ${os_name} ${arch_name}" >&2
      exit 1
      ;;
  esac
  asset="r10n-${platform_id}.tar.gz"

  rm -rf dist/r10n "dist/${asset}" dist/SHA256SUMS
  mkdir -p dist/r10n

  echo "Building dist/r10n/r10n (${platform_id}, v${PKG_VERSION})..."
  "$BLOOD_BIN" build r10n.main -o dist/r10n/r10n
  chmod 755 dist/r10n/r10n

  # Preserve the bundle layout checked by r10n <= 0.18.0 in-place upgrades.
  mkdir -p dist/r10n/libexec/r10n-python/_internal
  cat > dist/r10n/libexec/r10n-python/r10n-python <<'EOF'
#!/bin/sh
echo "r10n is now a standalone native Blood binary and does not use a Python sidecar." >&2
exit 1
EOF
  chmod 755 dist/r10n/libexec/r10n-python/r10n-python
  cat > dist/r10n/libexec/r10n-python/_internal/README <<'EOF'
Compatibility marker for r10n <= 0.18.0 in-place upgrades.
r10n is now a standalone native Blood binary with no Python runtime.
EOF
  chmod 644 dist/r10n/libexec/r10n-python/_internal/README

  local bin_abs
  bin_abs="$(pwd)/dist/r10n/r10n"

  echo "Running outside-checkout smoke tests..."
  python3 - "$bin_abs" "$PKG_VERSION" <<'PY'
import json
import struct
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path

binary = sys.argv[1]
expected_version = sys.argv[2]

def run(args, cwd):
    proc = subprocess.run([binary, *args], cwd=cwd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(
            f"Smoke command {args} failed (rc={proc.returncode}):\n"
            f"stdout:\n{proc.stdout}\nstderr:\n{proc.stderr}"
        )
    return proc.stdout

def png_chunk(chunk_type, data):
    payload = chunk_type + data
    return struct.pack(">I", len(data)) + payload + struct.pack(">I", zlib.crc32(payload) & 0xFFFFFFFF)

with tempfile.TemporaryDirectory(prefix="r10n-smoke-") as tmp:
    t = Path(tmp)

    ver_out = run(["--version"], tmp).strip()
    expected_ver_line = f"r10n, version {expected_version}"
    if ver_out != expected_ver_line:
        raise RuntimeError(f"Expected --version output {expected_ver_line!r}, got {ver_out!r}")

    listing = json.loads(run(["list", "--json"], tmp))
    if listing.get("protocol") != 2 or listing.get("version") != expected_version:
        raise RuntimeError(f"Unexpected list --json metadata: {listing}")
    automations = listing.get("automations")
    if not automations:
        raise RuntimeError("list --json returned empty automations list")
    has_contacts = False
    for task in automations:
        if task.get("id") == "contacts":
            has_contacts = True
        props = task.get("input_schema", {}).get("properties", {})
        field_order = task.get("field_order", [])
        if len(field_order) != len(props) or set(field_order) != set(props.keys()):
            raise RuntimeError(
                f"field_order/properties mismatch for {task.get('id')}: {field_order} vs {list(props.keys())}"
            )
    if not has_contacts:
        raise RuntimeError("list --json catalog is missing the contacts automation")

    status = json.loads(run(["status", "--json"], tmp))
    if "settings_path" not in status:
        raise RuntimeError(f"status --json missing settings_path: {status}")

    # Legacy updater compatibility probe (matches r10n <= 0.18.0 validateReleaseBundle).
    probe_numbers = t / "probe-numbers.txt"
    probe_numbers.write_text("+94771234567\n", encoding="utf-8")
    probe_vcf = t / "probe-contacts.vcf"
    probe_payload = json.dumps({
        "input_file": str(probe_numbers),
        "output_file": str(probe_vcf),
        "prefix": "Upgrade",
    })
    probe_out = run(
        ["run", "contacts", "--input-json", probe_payload, "--json", "--yes"],
        tmp,
    )
    probe_events = [json.loads(line) for line in probe_out.splitlines() if line.strip()]
    hello = started = completed = artifact = False
    for ev in probe_events:
        if completed or (not hello and ev.get("type") != "hello"):
            raise RuntimeError(f"Invalid contacts probe event order: {probe_events}")
        ev_type = ev.get("type")
        if ev_type == "hello":
            if hello or ev.get("protocol") != 2:
                raise RuntimeError(f"Invalid contacts probe handshake: {ev}")
            hello = True
        elif ev_type == "started":
            if started or ev.get("protocol") != 2 or ev.get("automation") != "contacts":
                raise RuntimeError(f"Invalid contacts probe started event: {ev}")
            started = True
        elif ev_type in ("artifact", "log", "progress"):
            if not started:
                raise RuntimeError(f"contacts probe event before started: {ev}")
            if ev_type == "artifact" and ev.get("path") == str(probe_vcf):
                artifact = True
        elif ev_type == "completed":
            if (
                not started
                or ev.get("automation") != "contacts"
                or ev.get("success") is not True
                or not isinstance(ev.get("result"), dict)
            ):
                raise RuntimeError(f"contacts probe did not succeed: {ev}")
            completed = True
        else:
            raise RuntimeError(f"contacts probe failed with event: {ev}")
    if not completed or not artifact:
        raise RuntimeError(f"contacts probe missing completed/artifact: {probe_events}")
    probe_vcf_text = probe_vcf.read_text(encoding="utf-8")
    if probe_vcf_text.count("BEGIN:VCARD") != 1 or "+94771234567" not in probe_vcf_text:
        raise RuntimeError(f"Invalid probe VCF output: {probe_vcf_text!r}")

    # Contacts smoke test (valid Sri Lankan phone numbers).
    numbers_file = t / "numbers.txt"
    numbers_file.write_text("+94771234567\n0712345678\n", encoding="utf-8")
    vcf_file = t / "contacts.vcf"
    contacts_out = run(
        ["contacts", "-i", str(numbers_file), "-o", str(vcf_file), "--yes", "--json"],
        tmp,
    )
    events = [json.loads(line) for line in contacts_out.splitlines() if line.strip()]
    completed = [e for e in events if e.get("type") == "completed"]
    if not completed or not completed[-1].get("success"):
        raise RuntimeError(f"contacts --yes --json did not complete successfully: {events}")
    vcf_text = vcf_file.read_text(encoding="utf-8")
    if "BEGIN:VCARD" not in vcf_text or "END:VCARD" not in vcf_text or "+94771234567" not in vcf_text:
        raise RuntimeError(f"Invalid VCF output: {vcf_text!r}")

    # Images smoke test (synthetic 2x2 RGB PNG -> WebP).
    ihdr = struct.pack(">IIBBBBB", 2, 2, 8, 2, 0, 0, 0)
    raw = b"".join(b"\x00" + b"\xff\x00\x00\x00\xff\x00" for _ in range(2))
    png_bytes = (
        b"\x89PNG\r\n\x1a\n"
        + png_chunk(b"IHDR", ihdr)
        + png_chunk(b"IDAT", zlib.compress(raw))
        + png_chunk(b"IEND", b"")
    )
    img_in = t / "images-in"
    img_out = t / "images-out"
    img_in.mkdir()
    (img_in / "sample.png").write_bytes(png_bytes)

    images_out = run(
        ["images", "-i", str(img_in), "-o", str(img_out), "--yes", "--json"],
        tmp,
    )
    img_events = [json.loads(line) for line in images_out.splitlines() if line.strip()]
    img_completed = [e for e in img_events if e.get("type") == "completed"]
    if not img_completed or not img_completed[-1].get("success"):
        raise RuntimeError(f"images --yes --json did not complete successfully: {img_events}")

    webp_path = img_out / "sample.webp"
    if not webp_path.is_file():
        raise RuntimeError(f"Expected WebP output missing: {webp_path}")
    webp_bytes = webp_path.read_bytes()
    if len(webp_bytes) < 12 or webp_bytes[:4] != b"RIFF" or webp_bytes[8:12] != b"WEBP":
        raise RuntimeError(f"Output is not a valid WebP file: {webp_bytes[:16]!r}")

print("Smoke tests passed (--version, list, status, contacts VCF, images WebP).")
PY

  echo "Packaging dist/${asset}..."
  COPYFILE_DISABLE=1 tar -C dist -czf "dist/${asset}" r10n

  echo "Validating dist/${asset} layout..."
  python3 - "dist/${asset}" <<'PY'
import posixpath
import sys
import tarfile

archive = sys.argv[1]
seen_exec = {}
has_internal_file = False

with tarfile.open(archive, "r:gz") as tf:
    for member in tf.getmembers():
        raw_name = member.name
        if not raw_name or raw_name.startswith("/") or "\\" in raw_name or ":" in raw_name or "\x00" in raw_name:
            raise RuntimeError(f"Unsafe archive path: {raw_name!r}")
        if ".." in raw_name.split("/"):
            raise RuntimeError(f"Traversal archive path: {raw_name!r}")
        norm = posixpath.normpath(raw_name)
        if norm != "r10n" and not norm.startswith("r10n/"):
            raise RuntimeError(f"Archive path outside r10n/: {raw_name!r}")
        if posixpath.basename(norm).startswith("._"):
            raise RuntimeError(f"Unexpected AppleDouble entry in archive: {raw_name!r}")
        if not (member.isreg() or member.isdir()):
            raise RuntimeError(f"Unsupported archive entry (only regular files and dirs allowed): {norm}")
        if norm in ("r10n/r10n", "r10n/libexec/r10n-python/r10n-python"):
            if not member.isreg() or (member.mode & 0o111) == 0:
                raise RuntimeError(f"Required executable is not a regular executable file: {norm} (mode={oct(member.mode)})")
            seen_exec[norm] = member.mode
        if member.isreg() and norm.startswith("r10n/libexec/r10n-python/_internal/"):
            has_internal_file = True

for required in ("r10n/r10n", "r10n/libexec/r10n-python/r10n-python"):
    if required not in seen_exec:
        raise RuntimeError(f"Missing required executable in archive: {required}")
if not has_internal_file:
    raise RuntimeError("Archive missing regular file under r10n/libexec/r10n-python/_internal/")

print(f"Archive layout valid: {archive}")
PY

  echo "Writing dist/SHA256SUMS..."
  (
    cd dist
    if command -v sha256sum >/dev/null 2>&1; then
      sha256sum "$asset" > SHA256SUMS
    elif command -v shasum >/dev/null 2>&1; then
      shasum -a 256 "$asset" > SHA256SUMS
    else
      echo "No SHA-256 tool found (sha256sum or shasum required)." >&2
      exit 1
    fi
  )

  echo "Built dist/${asset} and dist/SHA256SUMS"
}

cmd_help() {
  cat <<'EOF'
Usage: ./setup.sh <command> [args...]

Commands:
  setup, dev    Verify blood --version and fetch packages
  run [args...] Run r10n from source (blood run r10n.main -- ...)
  lint          Run blood lint
  test [args..] Run blood test
  version       Verify package.blood and src/version.blood declare the same version
  check         Run full verification gate (version, blood check, test, lint, site build)
  docs          Build the documentation site (sh site/build.sh)
  serve         Build and serve site/dist on http://localhost:8000
  build         Build dist/r10n/r10n, smoke-test outside checkout, package tarball & SHA256SUMS
  help          Show this help message
EOF
}

command="${1:-help}"
if [ "$#" -gt 0 ]; then shift; fi

case "$command" in
  setup|dev)
    cmd_setup
    ;;
  run)
    require_blood
    "$BLOOD_BIN" run r10n.main -- "$@"
    ;;
  lint)
    require_blood
    "$BLOOD_BIN" lint
    ;;
  test)
    require_blood
    "$BLOOD_BIN" test "$@"
    ;;
  version)
    cmd_version
    ;;
  check)
    cmd_check
    ;;
  docs)
    sh site/build.sh
    ;;
  serve)
    sh site/build.sh && python3 -m http.server -d site/dist 8000
    ;;
  build)
    cmd_build
    ;;
  help|-h|--help)
    cmd_help
    ;;
  *)
    echo "Unknown command: $command. Run ./setup.sh help." >&2
    exit 2
    ;;
esac
