#!/usr/bin/env bash
# Legt build/state.enc als einzigen Commit in den Zweig "data". Ohne Verlauf, damit das Projekt nicht wächst.
set -euo pipefail
blob=$(git hash-object -w build/state.enc)
tree=$(printf '100644 blob %s\tstate.enc\n' "$blob" | git mktree)
commit=$(GIT_AUTHOR_NAME=wohnradar GIT_AUTHOR_EMAIL=wohnradar@users.noreply.github.com \
  GIT_COMMITTER_NAME=wohnradar GIT_COMMITTER_EMAIL=wohnradar@users.noreply.github.com \
  git commit-tree "$tree" -m "Stand $(date -u +%F)")
git push --force origin "$commit:refs/heads/data"
