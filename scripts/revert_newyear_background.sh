#!/usr/bin/env bash
# Revert the S.E.E. website from the seasonal New Year 2027 background
# back to the original images/background.png artwork.
#
# The seasonal change went live in merge commit eab1d7f ("Merge New Year
# 2027 seasonal background") on main. Reverting that merge restores every
# page to the old background and removes the split hero.
#
# Usage:  ./scripts/revert_newyear_background.sh [--dry-run]
set -euo pipefail

REPO="${REPO:-/home/coder/see-website}"
MERGE_COMMIT="${MERGE_COMMIT:-eab1d7f}"
DRY_RUN=0
[[ "${1:-}" == "--dry-run" ]] && DRY_RUN=1

cd "$REPO"

# always work from a clean, current main
git checkout main
git pull --ff-only origin main

echo "== repo: $REPO"
echo "== branch: $(git rev-parse --abbrev-ref HEAD)"
echo "== target merge commit: $MERGE_COMMIT"
git log --oneline -1 "$MERGE_COMMIT"

if git merge-base --is-ancestor "$MERGE_COMMIT" HEAD; then
  echo "== merge commit is an ancestor of HEAD: revert applies cleanly"
else
  echo "!! merge commit $MERGE_COMMIT is NOT an ancestor of HEAD - inspect manually" >&2
  exit 1
fi

if [[ $DRY_RUN -eq 1 ]]; then
  echo "== DRY RUN - would run: git revert -m 1 $MERGE_COMMIT && git push origin main"
  git revert --no-commit -m 1 "$MERGE_COMMIT" >/dev/null 2>&1 || true
  echo "== resulting diff vs HEAD:"
  git diff --stat HEAD || true
  git revert --abort 2>/dev/null || git reset --hard HEAD >/dev/null
  echo "== dry run complete, working tree restored"
  exit 0
fi

git revert -m 1 --no-edit "$MERGE_COMMIT"

echo "== verifying the old background is back:"
grep -n "background.png" index.html | head -3
grep -q "background.png" index.html || { echo "!! index.html does not reference background.png" >&2; exit 1; }
grep -q "hero-split" index.html && { echo "!! hero-split still present" >&2; exit 1; }
echo "== OK: index.html back to background.png, split hero gone"

git push origin main
echo "== pushed to origin/main"

# GitHub Pages serves the previous build for ~60s after a push.
sleep 75
echo "== live check:"
curl -sSL https://xn--jdyy4wx1d1rh.com/ | grep -c 'background.png' || true
curl -sSL -o /dev/null -w "old background asset: %{http_code} %{size_download}b\n" \
  https://xn--jdyy4wx1d1rh.com/images/background.png
curl -sSL -o /dev/null -w "seasonal asset (expect 404): %{http_code}\n" \
  https://xn--jdyy4wx1d1rh.com/images/background-2027.png
