#!/usr/bin/env bash
# One command: bash run.sh [WORKDIR]   (needs git and uv; about 1 GB of disk)
# Clones the head of vLLM PR #66680 at a pinned commit, installs a minimal CPU
# environment, checks the harness against published GPU counts, runs the grid.
# SETUP_ONLY=1 bash run.sh stops after the check; that is enough for try_your_load.py.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
work="${1:-$here/work}"
commit=9766401f19d27a9c68d407d1f6bd1e732f5e9004
mkdir -p "$work"; work="$(cd "$work" && pwd)"
if [ ! -d "$work/src/.git" ]; then
  git init -q "$work/src"
  cd "$work/src"
  git remote add origin https://github.com/vllm-project/vllm.git
  git config remote.origin.promisor true
  git config remote.origin.partialclonefilter blob:none
  git sparse-checkout set --cone vllm tests/v1/core tests/v1/kv_connector
  git fetch -q --depth 1 --filter=blob:none origin "$commit"
  git checkout -q FETCH_HEAD
fi
[ "$(git -C "$work/src" rev-parse HEAD)" = "$commit" ]
[ -d "$work/venv" ] || uv venv -q -p 3.13 "$work/venv"
index=()
[ "$(uname)" = Linux ] && index=(--torch-backend cpu)
uv pip install -q -p "$work/venv/bin/python" ${index[@]+"${index[@]}"} -r "$here/requirements.txt"
cd "$here"
"$work/venv/bin/python" admission.py gate "$work/src" 2>gate.err | tee gate.log || { echo "The check failed. Last lines of gate.err:" >&2; tail -n 25 gate.err >&2; exit 1; }
grep -q "GATE PASSED" gate.log
[ -z "${SETUP_ONLY:-}" ] || { echo "Set-up done."; exit 0; }
"$work/venv/bin/python" admission.py grid "$work/src" "$work/grid.json" 2>/dev/null
"$work/venv/bin/python" summarize.py "$work/grid.json" | tee tables.md
"$work/venv/bin/python" admission.py fixed "$work/src" 2>/dev/null | tee fixed.md
