#!/bin/bash
# Runs on the Colab VM: serve original weights with vLLM on loopback, at the
# port the tunnel forwards. Much faster than llama.cpp with many requests at once.
#   colab_vllm.sh prepare REPO REVISION NAME
#   colab_vllm.sh serve NAME TOOL_PARSER REASONING_PARSER
set -euo pipefail
VLLM=0.35.0
cd /content
case $1 in
prepare)
  which uv > /dev/null || pip -q install uv
  [ -d vllm-env ] || { uv venv -q vllm-env --python 3.12; uv pip install -q --python vllm-env/bin/python "vllm==$VLLM"; }
  hf download "$2" --revision "$3" --local-dir "hfm/$4" > "download-$4.log" 2>&1
  ;;
serve)
  pkill -x llama-server || true
  pkill -f "vllm serv[e]" || true
  sleep 4
  nohup vllm-env/bin/vllm serve "hfm/$2" --served-model-name "$2" --host 127.0.0.1 --port 18080 \
    --max-model-len 65536 --gpu-memory-utilization 0.92 --max-num-seqs 32 --enable-prefix-caching \
    --limit-mm-per-prompt '{"image":0,"video":0}' \
    --enable-auto-tool-choice --tool-call-parser "$3" --reasoning-parser "$4" > server.log 2>&1 < /dev/null &
  until curl -sf localhost:18080/health > /dev/null; do kill -0 $! 2> /dev/null || { tail -30 server.log; exit 1; }; sleep 2; done
  nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader
  ;;
esac
