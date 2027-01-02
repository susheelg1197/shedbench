#!/bin/sh
# Usage: run.sh <label> <litellm tree>. Needs redis-server on 127.0.0.1:6392, mock.py on :8898, PY set to the
# venv's python, and LITELLM_MASTER_KEY / MOCK_API_KEY exported (test values). One 2-worker proxy per leg, Redis flushed.
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
LABEL=$1
TREE=$2
echo "tree: $TREE ($(git -C "$TREE" rev-parse HEAD 2>/dev/null || cat "$TREE/COMMIT"))"
"$PY" -c "import redis; redis.Redis(port=6392).flushall()"
# The venv's litellm_cli shim points at site-packages/litellm/cli; point it at this tree's instead.
SHIM=$(mktemp -d)
mkdir "$SHIM/litellm_cli"
echo "__path__ = ['$TREE/litellm/cli']" > "$SHIM/litellm_cli/__init__.py"
cd "$TREE"
PYTHONPATH="$SHIM:$TREE" LITELLM_LOCAL_MODEL_COST_MAP=True "$PY" litellm/proxy/proxy_cli.py --config "$HERE/config.yaml" --num_workers 2 \
  --use_v2_migration_resolver > "$HERE/proxy_$LABEL.log" 2>&1 &
PROXY_PID=$!
until curl -sf http://127.0.0.1:4000/health/liveliness >/dev/null; do sleep 1; done
sleep 5
"$PY" "$HERE/load.py" "$LABEL"
kill "$PROXY_PID"; wait "$PROXY_PID" 2>/dev/null || true
pkill -f "proxy_cli.py --config $HERE/config.yaml" || true
sleep 2
rm -r "$SHIM"
