#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
repo=$(git -C "${1:-.}" rev-parse --show-toplevel)
cd "$here"
for tree in base src; do
  case "$tree" in
    base) ref=82b6f68b2d1a93aac3e1e48cbcc35bb2c3970482 ;;
    src) ref=f0086d7219ebb30bf10a12377ddeb3446668aa44 ;;
  esac
  mkdir "$tree"
  git -C "$repo" archive "$ref" | tar xf - -C "$tree"
  (
    cd "$tree"
    export GIT_CEILING_DIRECTORIES="$here"
    git apply --no-index --check "../$tree.patch"
    git apply --no-index "../$tree.patch"
    git apply --no-index "../label.patch"
    if [[ ${SKIP_SPIRV:-0} != 1 ]]; then
      bash .config/mise/tasks/deps/spirv
    fi
  )
done
