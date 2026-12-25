# Standard developer interface. Run `just` to list recipes; CI runs the same ones.

default:
    @just --list

# Check README.md and every tracked Markdown file's local links, anchors and fences (offline)
check:
    python3 -I scripts/check_readme.py

# Reproduce the applicable CI checks locally
ci-checks: check
