#!/usr/bin/env bash
# Release gate. Three checks:
#   1. No personal data in text that ships as skill behavior.
#   2. No em dashes in any shipped text (markdown, manifests, installer, scripts).
#   3. None of the filler words that make prose read as machine-written, in any markdown.
# Usage: check-leaks.sh [root]   (default: the repo containing this script)
set -uo pipefail

ROOT="${1:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"
status=0

# Scoped on purpose. README, LICENSE and .claude-plugin/ are excluded because
# author attribution legitimately carries the maintainer's name and handle.
# ponytail: find-based globbing, fine at this repo size.
scoped_files() {
  find "$ROOT/skills" "$ROOT/commands" -type f \( -name '*.md' -o -name '*.py' \) 2>/dev/null
  find "$ROOT/tests" -type f \( -name '*.py' -o -name '*.md' \) 2>/dev/null
  find "$ROOT" -maxdepth 1 -name '*.md' -not -name 'README.md' -type f 2>/dev/null
  return 0
}

all_text() {
  find "$ROOT" -type f \( -name '*.md' -o -name '*.json' -o -name '*.js' -o -name '*.py' \) \
    -not -path '*/.git/*' -not -path '*/node_modules/*' 2>/dev/null
  return 0
}

all_markdown() {
  find "$ROOT" -name '*.md' -type f -not -path '*/.git/*' -not -path '*/node_modules/*' 2>/dev/null
  return 0
}

# 'jainulabudeenm' is deliberately NOT here. It contains 'jainulabudeen', so
# denying that string would match the handle and fail every install instruction.
# The email is matched instead, which is unambiguous.
DENY='Porter|porter-work|theporter\.in|m\.jainulabudeen|com\.zain|Zain|/Users/|second-brain|02-areas/'

SLOP='delve|delves|delving|unlock|unlocks|unlocking|elevate|elevates|elevating|seamless|seamlessly|leverage|leverages|leveraging|game-changer|testament|fast-paced'

while IFS= read -r f; do
  [ -n "$f" ] || continue
  if hits="$(grep -nE "$DENY" "$f")"; then
    echo "LEAK  $f"
    printf '%s\n' "$hits" | sed 's/^/        /'
    status=1
  fi
done < <(scoped_files)

while IFS= read -r f; do
  [ -n "$f" ] || continue
  if hits="$(grep -n "$(printf '\xe2\x80\x94')" "$f")"; then
    echo "EMDASH  $f"
    printf '%s\n' "$hits" | sed 's/^/        /'
    status=1
  fi
done < <(all_text)

while IFS= read -r f; do
  [ -n "$f" ] || continue
  if hits="$(grep -niwE "$SLOP" "$f")"; then
    echo "SLOP  $f"
    printf '%s\n' "$hits" | sed 's/^/        /'
    status=1
  fi
done < <(all_markdown)

[ "$status" -eq 0 ] && echo "check-leaks: clean"
exit "$status"
