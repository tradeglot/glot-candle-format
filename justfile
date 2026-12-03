# One command an agent runs before reporting done.
set shell := ["bash", "-euo", "pipefail", "-c"]

check: test hygiene

# Needs: pip install pyarrow jsonschema pytest
test:
    @python3 -m pytest 2>&1 | tail -n 30

hygiene:
    @python3 scripts/check_repo_hygiene.py
    @python3 scripts/check_public.py | tail -n 20

test-all: test
