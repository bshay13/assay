#!/usr/bin/env bash
# personalize.sh — rewrite the original author's strings to your own.
#
# Usage:
#   ./scripts/personalize.sh "<your-name>" "<project-1>" "<project-2>"
#
# Makes a .backup-<timestamp>/ copy before rewriting. Diff before committing.

set -euo pipefail

if [ $# -lt 1 ]; then
  cat <<'USAGE'
Usage: ./scripts/personalize.sh "<your-name>" ["<project-1>" "<project-2>"]

Replaces:
  "the engineer" -> <your-name>   (the neutral voice the skills are written in;
                                   also "The engineer", "the engineer's", "Engineer:")
  Brandon        -> <your-name>   (legacy copies written before the neutral voice)
  auto-co        -> <project-1> (if supplied)
  margin-invest  -> <project-2> (if supplied)

Does NOT touch:
  - "personal" project namespace
  - Risk tier names (TRIVIAL/LOW/MEDIUM/HIGH/CRITICAL)
  - Pipeline step names and numbers
  - Skill IDs in YAML frontmatter
USAGE
  exit 1
fi

NAME="$1"
PROJ1="${2:-}"
PROJ2="${3:-}"

REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
STAMP="$(date +%Y%m%d-%H%M%S)"
BACKUP="$REPO_ROOT/.backup-$STAMP"

# Both the Claude Code surface and the Codex surface carry the author's strings.
TARGETS=()
for d in .claude .agents; do
  [ -d "$REPO_ROOT/$d" ] && TARGETS+=("$REPO_ROOT/$d")
done

if [ "${#TARGETS[@]}" -eq 0 ]; then
  echo "ERROR: expected $REPO_ROOT/.claude to exist. Run this from the repo root."
  exit 1
fi

# Validate before touching anything: a failure must not leave a half-rewritten tree.
for t in "$NAME" "$PROJ1" "$PROJ2"; do
  case "$t" in
    *$'\n'*) echo "ERROR: values must be single-line."; exit 1 ;;
  esac
done

mkdir -p "$BACKUP"
for t in "${TARGETS[@]}"; do
  echo "Backing up $t -> $BACKUP/$(basename "$t")"
  cp -R "$t" "$BACKUP/$(basename "$t")"
done

# Detect sed flavor (BSD vs GNU)
if sed --version >/dev/null 2>&1; then
  SED_INPLACE=(-i)
else
  SED_INPLACE=(-i '')
fi

# Escape a literal for the replacement side of s/// (\, /, &) and for the
# pattern side (regex metacharacters), so "R&D" or "Acme/Co" are taken literally.
escape_replacement() { printf '%s' "$1" | sed -e 's/[\\/&]/\\&/g'; }
escape_pattern()     { printf '%s' "$1" | sed -e 's/[][\\/.*^$]/\\&/g'; }

# bash 3.2 (stock macOS) lacks the bash-4 array builtin; read NUL-delimited paths instead.
FILES=()
for t in "${TARGETS[@]}"; do
  while IFS= read -r -d '' f; do
    FILES+=("$f")
  done < <(find "$t" -type f -name '*.md' -print0)
done

replace() {
  local from="$1" to="$2"
  if [ -z "$to" ]; then return 0; fi
  local pat rep
  pat="$(escape_pattern "$from")"
  rep="$(escape_replacement "$to")"
  echo "  $from -> $to"
  local f
  for f in "${FILES[@]}"; do
    sed "${SED_INPLACE[@]}" "s/$pat/$rep/g" "$f"
  done
}

# "engineer-in-the-loop" is the name of a pattern, not a reference to a person.
# Hide it while the role is swapped for a name, then put it back.
protect() {
  local f
  for f in "${FILES[@]}"; do
    sed "${SED_INPLACE[@]}" "s/ngineer-in-the-loop/ngineer@@ITL@@/g" "$f"
  done
}
unprotect() {
  local f
  for f in "${FILES[@]}"; do
    sed "${SED_INPLACE[@]}" "s/ngineer@@ITL@@/ngineer-in-the-loop/g" "$f"
  done
}

echo "Rewriting:"
protect
# Longest forms first so "the engineer's" is not half-rewritten.
replace "The engineer's" "$NAME's"
replace "the engineer's" "$NAME's"
replace "The engineer" "$NAME"
replace "the engineer" "$NAME"
replace "Engineer approval" "$NAME approval"
replace "Engineer Approval" "$NAME approval"
replace "Engineer decision" "$NAME decision"
replace "Engineer:" "$NAME:"
replace "Brandon" "$NAME"
unprotect
replace "auto-co" "$PROJ1"
replace "margin-invest" "$PROJ2"

# Runtime config: where tickets, the glossary, and the TDD floor live on THIS
# machine. Written once at install; personalize.sh never overwrites an existing
# one, so re-running it is safe.
CONFIG_PATH="$HOME/.claude/assay.config.json"
echo
if [ -f "$CONFIG_PATH" ]; then
  echo "Runtime config already present: $CONFIG_PATH (left untouched)"
else
  python3 "$REPO_ROOT/scripts/assay_config.py" --init
  echo "  edit it to change ticket backend, glossary path, or TDD floor"
fi

echo
echo "Done. Diff against backup:"
for t in "${TARGETS[@]}"; do
  echo "  diff -ru \"$BACKUP/$(basename "$t")\" \"$t\""
done
echo
echo "If anything looks wrong, restore with:"
for t in "${TARGETS[@]}"; do
  echo "  rm -rf \"$t\" && cp -R \"$BACKUP/$(basename "$t")\" \"$t\""
done
