#!/bin/bash
# Runs on the Colab VM: build llama.cpp for its GPU, fetch the model, serve it on
# loopback only. The harness reaches it through an SSH tunnel.
#   colab_serve.sh prepare REPO REVISION FILE
#   colab_serve.sh serve FILE ALIAS SLOTS CONTEXT   (slots share the context)
set -euo pipefail
LLAMA_TAG=v1.2.0
cd /content
case $1 in
prepare)
  hf download "$2" "$4" --revision "$3" --local-dir models > download.log 2>&1 &
  fetch=$!
  [ -d llama.cpp ] || git clone -q --depth 1 --branch "$LLAMA_TAG" https://github.com/ggml-org/llama.cpp
  cmake -S llama.cpp -B build -DGGML_CUDA=ON -DCMAKE_CUDA_ARCHITECTURES="$(nvidia-smi --query-gpu=compute_cap --format=csv,noheader | head -1 | tr -d .)" -DCMAKE_BUILD_TYPE=Release > build.log 2>&1
  cmake --build build --target llama-server -j "$(nproc)" >> build.log 2>&1
  wait $fetch
  git -C llama.cpp rev-parse HEAD
  sha256sum "models/$4"
  ;;
serve)
  pkill -x llama-server || true
  sleep 2
  nohup build/bin/llama-server -m "models/$2" --alias "$3" --host 127.0.0.1 --port 18080 -ngl 99 -fa on \
    -np "$4" -kvu -c "$5" -ctk q8_0 -ctv q8_0 --jinja --metrics > server.log 2>&1 < /dev/null &
  until curl -sf localhost:18080/health > /dev/null; do kill -0 $! 2> /dev/null || { tail -30 server.log; exit 1; }; sleep 2; done
  nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader
  ;;
esac
