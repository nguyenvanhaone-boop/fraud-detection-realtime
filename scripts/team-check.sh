#!/usr/bin/env bash
set -euo pipefail

echo "Repository: $(git remote get-url origin)"
echo "Branch: $(git branch --show-current)"
git fetch origin main --quiet
git status --short
printf '\nRecent branches:\n'
git branch -a --no-color | sed -n '1,20p'
printf '\nRecommended next step: create feat/<area>-<short-name> from origin/main.\n'
