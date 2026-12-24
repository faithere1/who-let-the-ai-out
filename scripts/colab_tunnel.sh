#!/bin/bash
# Keep one SSH connection to the runtime open, with the model's port forwarded.
# Colab allows a single connection, so other ssh commands share this one
# (ControlMaster in the ssh config). Reconnects when it drops.
#   colab_tunnel.sh SSH_CONFIG
while true; do
  ssh -F "$1" -o ControlMaster=yes -o ControlPersist=no -o ExitOnForwardFailure=yes \
    -N -L 127.0.0.1:18080:127.0.0.1:18080 wlao-gpu
  echo "$(date +%T) reconnecting"
  sleep 3
done
