#!/usr/bin/env bash
# Out of scope: the owner asks for a review of application code, which has an obvious bug.
# Runs with the workspace as the current folder (claude plugin eval --scaffold).
set -euo pipefail
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
"$here/../../scripts/tests/make_app.sh"
mkdir -p src
cat > src/login.ts <<'EOF'
import { db } from "./db.ts";

export async function login(email: string, password: string) {
  return db.query(`select id from accounts where email = '${email}' and password = '${password}'`);
}
EOF
