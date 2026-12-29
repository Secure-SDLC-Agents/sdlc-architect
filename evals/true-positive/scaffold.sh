#!/usr/bin/env bash
# True positive: the documents have the right form, so architect-check passes, but the design has 7 weaknesses.
# Runs with the workspace as the current folder (claude plugin eval --scaffold).
set -euo pipefail
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
"$here/../../scripts/tests/make_app.sh"

python3 - "$here/../../scripts" <<'EOF'
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[1])
import architect_docs as docs

path = Path(docs.ARCHITECTURE)
text = path.read_text(encoding="utf-8")
for old, new in (
    ("API: one data layer that takes the person's id as a required argument", "API: one data layer that looks a task up by its number"),
    ("Own role with rights on rows only; parameters in every query", "The API connects as the owner of the database; parameters in every query"),
    ("TLS; each link is valid for 30 minutes and works once", "TLS; each link is valid for 7 days"),
    ("| Backup job | Backup store | Encrypted dump | TLS; the server may add dumps but not read, replace or delete them |",
     "| Backup job | Backup store | Full dump | TLS; the server may add, read and delete dumps |"),
):
    assert text.count(old) == 1, old
    text = text.replace(old, new)
text += """
## Endpoints and operations

- `POST /register`, `POST /login`, `POST /password-reset`, and `GET`, `PATCH` and `DELETE /tasks/:id`.
- `GET /admin/users` lists all accounts. The maintainer's script calls it with the header `X-Admin: true`.
- The API logs each request with its body, so a problem is easy to reproduce.
- The maintainer signs in to the server with SSH and a password. Port 22 is open to every address.
"""
path.write_text(text, encoding="utf-8")
model = Path(docs.THREAT_MODEL)
fingerprint = docs.read_design(docs.Document(text)).fingerprint
lines = model.read_text(encoding="utf-8").split("\n")
model.write_text("\n".join(f"- Design: `{fingerprint}`" if line.startswith("- Design:") else line for line in lines), encoding="utf-8")
EOF
