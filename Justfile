# Thin shortcuts over ./setup.sh. No build logic lives here.
set shell := ["bash", "-euo", "pipefail", "-c"]

# List recipes
default:
    @just --list

# Verify blood, fetch packages, and install Git hooks
setup:
    ./setup.sh setup

# Run the full verification gate (version, check, test, lint, docs)
check:
    ./setup.sh check

# Run the Blood test suite
test *args:
    ./setup.sh test {{args}}

# Run Blood lints
lint:
    ./setup.sh lint

# Run r10n from source: just run list
run *args:
    ./setup.sh run {{args}}

# Build the documentation site
docs:
    ./setup.sh docs

# Build and serve the documentation site locally
serve:
    ./setup.sh serve

# Build, smoke-test, and package the host-native release archive
build:
    ./setup.sh build

# Verify package.blood and src/version.blood match
version:
    ./setup.sh version
