#!/usr/bin/env bash
set -euo pipefail

echo "[SmartPark] Stopping Gunicorn service safely..."
if systemctl is-active --quiet gunicorn; then
  systemctl stop gunicorn
fi
echo "[SmartPark] Gunicorn stopped."
