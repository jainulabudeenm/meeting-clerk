#!/usr/bin/env bash
# Rebuild the .skill bundles from the skills/ folders.
# The folders are the source of truth: npx and the plugin install the folders. The .skill zips are for uploading to claude.ai.
# Run this after editing anything under skills/.
set -euo pipefail

cd "$(dirname "$0")/.."

for name in meeting-clerk class-recap; do
  rm -f "skills/$name.skill"
  (cd skills && zip -qrD "$name.skill" "$name" -x '.*' -x '*/.*' -x '*__pycache__*')
  echo "packed skills/$name.skill"
  unzip -Z1 "skills/$name.skill" | sed 's/^/  /'
done
