#!/usr/bin/env bash
# Shows the commit gate doing its one job, in a throwaway repo.
# Run from the repo root:  bash demo/gate-demo.sh
set -eu
ASSAY="$(cd "$(dirname "$0")/.." && pwd)"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
cd "$TMP"
git init -q . && git config user.email demo@example.com && git config user.name demo
git config core.hooksPath "$ASSAY/hooks/git"
# the hook runs scripts/ from the repo being committed, so link them in
ln -s "$ASSAY/scripts" scripts && echo "scripts" >> .git/info/exclude
mkdir -p app/auth && echo "# app" > README.md
git add -A && git -c core.hooksPath=/dev/null commit -qm "init"

say() { printf '\n\033[1m$ %s\033[0m\n' "$*"; }

say "# an agent edits auth code and tries to commit"
echo 'def login(user): return True  # TODO check password' > app/auth/session.py
git add -A
say 'git commit -m "feat: add login"'
git commit -m "feat: add login" || true

say "# the escape hatch is explicit and recorded"
git commit -q -m "feat: add login" -m "Security-Review: skipped -- demo stub, not shipped" \
  && echo "committed, and the skip is in git log"
