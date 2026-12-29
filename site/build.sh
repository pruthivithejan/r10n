#!/bin/sh
set -eu

SITE_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
cd "$SITE_DIR"

BLOOD_WEB_REV="49f7dca595840836a4edbdd2894113de9f5e3cd0"
BLOOD_WEB_URL="https://github.com/anomalyco/blood-web.git"

if [ -n "${BLOOD_BIN:-}" ]; then
  BLOOD="$BLOOD_BIN"
elif command -v blood >/dev/null 2>&1; then
  BLOOD=$(command -v blood)
elif [ -x "$HOME/.blood/bin/blood" ]; then
  BLOOD="$HOME/.blood/bin/blood"
else
  echo "error: blood compiler not found (set BLOOD_BIN or add ~/.blood/bin to PATH)" >&2
  exit 1
fi

if [ ! -e .blood-web ]; then
  if [ -n "${BLOOD_WEB_DIR:-}" ]; then
    ln -s "$BLOOD_WEB_DIR" .blood-web
  else
    git init .blood-web >/dev/null
    git -C .blood-web remote add origin "$BLOOD_WEB_URL"
    git -C .blood-web fetch --depth 1 origin "$BLOOD_WEB_REV"
    git -C .blood-web checkout --detach FETCH_HEAD >/dev/null
  fi
fi

DB="${BLOOD_DB:-target/blood-store}"
mkdir -p target

"$BLOOD" --db "$DB" check --all-errors

if [ "${SKIP_TESTS:-0}" != "1" ]; then
  "$BLOOD" --db "$DB" test --engine native builder/site_tests.blood
fi

"$BLOOD" --db "$DB" build r10n_site.main -o target/r10n-site
./target/r10n-site dist .. "${BASE_PATH:-}"
