#!/usr/bin/env bash
# Copy the good example app into the current, empty folder. Used by the eval scaffolds.
set -euo pipefail
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
cp -R "$here/fixtures/good-app/." .
mv gitignore .gitignore
git init -q -b main
