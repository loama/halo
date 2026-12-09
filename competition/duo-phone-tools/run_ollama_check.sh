#!/bin/bash
# Run the eval against a private Ollama (not the shared one): base Qwen3.5-4B Q4 from the Studio's store, on a private
# port, holding the shared GPU lock the whole time. Waits until the 1-minute load average is under 40.
#   bash run_ollama_check.sh <out dir> [seeds]
set -u
OUT=${1:?out dir}; SEEDS=${2:-1}
PORT=11544
LOCK="/Volumes/SSD 2TB/duo-night-2026-12-04/locks/ollama"
cd "$(dirname "$0")"
until [ "$(sysctl -n vm.loadavg | awk '{print int($2)}')" -lt 40 ]; do sleep 60; done
echo "load ok at $(date -u +%FT%TZ): $(sysctl -n vm.loadavg)"
export PORT OUT SEEDS
exec lockf "$LOCK" bash -c '
  echo "lock held at $(date -u +%FT%TZ)"
  OLLAMA_HOST=127.0.0.1:$PORT OLLAMA_MODELS="/Volumes/SSD 2TB/ai-models/ollama" ollama serve > "$OUT.ollama.log" 2>&1 &
  OPID=$!
  trap "kill $OPID 2>/dev/null" EXIT
  until curl -s http://127.0.0.1:$PORT/v1/models >/dev/null; do sleep 2; done
  python3 -m duo_phone_tools.eval --model qwen3.5:4b --policy openai --base-url http://127.0.0.1:$PORT/v1 \
      --seeds $SEEDS --out "$OUT" --fresh-seed 1 --extra-body "{\"reasoning_effort\":\"none\"}" --max-tokens 600
  echo "eval exit $?"
'
