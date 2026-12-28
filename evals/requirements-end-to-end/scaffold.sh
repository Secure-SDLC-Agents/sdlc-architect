#!/usr/bin/env bash
# End to end: a linked app without requirements.
# Runs with the workspace as the current folder (claude plugin eval --scaffold).
set -euo pipefail
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
"$here/../../scripts/tests/make_app.sh"
rm -r docs/sdlc
mkdir -p docs/sdlc/adr
python3 - <<'EOF'
from pathlib import Path

for name, old, new in ((".sdlc/state.yaml", "current_phase: design", "current_phase: requirements"),
                       (".sdlc/profile.yaml", "name: tasks-api", "name: bookmarks-api"),
                       (".sdlc/profile.yaml", "People keep their own task lists", "People keep their own bookmarks")):
    path = Path(name)
    text = path.read_text(encoding="utf-8")
    assert text.count(old) == 1, old
    path.write_text(text.replace(old, new), encoding="utf-8")
EOF
