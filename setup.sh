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
  if command -v lefthook >/dev/null 2>&1; then
    lefthook install
  else
    echo "Note: lefthook not installed; skipping Git hook setup."
  fi
  echo "Ready. Run: ./setup.sh run -- --help"
}

cmd_version() {
  parse_versions
  echo "package.blood: $PKG_VERSION"
  echo "src/version.blood: $SRC_VERSION"
}

cmd_check_staged() {
  git diff --cached --check

  local max_bytes=$((2 * 1024 * 1024))
  local needs_blood_check=0
  local failed=0
  local path size

  while IFS= read -r -d '' path; do
    case "$path" in
      local/*|*/local/*|.coverage|*/.coverage|htmlcov/*|*/htmlcov/*|.env|.env.*|*/.env|*/.env.*)
        echo "Forbidden staged path: $path" >&2
        failed=1
        continue
        ;;
    esac

    size="$(git cat-file -s ":$path")"
    if [ "$size" -gt "$max_bytes" ]; then
      echo "Staged file exceeds 2 MB limit ($size bytes): $path" >&2
      failed=1
    fi

    if git show ":$path" | LC_ALL=C grep -qIE '^(<<<<<<<|>>>>>>>)([[:space:]]|$)|^=======$'; then
      echo "Conflict marker found in staged file: $path" >&2
      failed=1
    fi

    case "$path" in
      *.blood|package.blood|package.lock)
        needs_blood_check=1
        ;;
    esac
  done < <(git diff --cached --name-only -z --diff-filter=ACMR)

  if [ "$failed" -ne 0 ]; then
    exit 1
  fi

  if [ "$needs_blood_check" -eq 1 ]; then
    require_blood
    "$BLOOD_BIN" check
  fi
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
    if expected_version not in ver_out:
        raise RuntimeError(f"Expected version {expected_version!r} in --version output: {ver_out!r}")

    listing = json.loads(run(["list", "--json"], tmp))
    if listing.get("protocol") != 2 or listing.get("version") != expected_version:
        raise RuntimeError(f"Unexpected list --json metadata: {listing}")
    if not listing.get("automations"):
        raise RuntimeError("list --json returned empty automations list")

    status = json.loads(run(["status", "--json"], tmp))
    if "settings_path" not in status:
        raise RuntimeError(f"status --json missing settings_path: {status}")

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
  tar -C dist -czf "dist/${asset}" r10n/r10n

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
  setup, dev    Verify blood --version, fetch packages, and install lefthook hooks
  run [args...] Run r10n from source (blood run r10n.main -- ...)
  lint          Run blood lint
  test [args..] Run blood test
  version       Verify package.blood and src/version.blood declare the same version
  check-staged  Validate staged changes (whitespace, forbidden paths, >2 MB, conflicts, blood check)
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
  check-staged)
    cmd_check_staged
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
