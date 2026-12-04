#!/usr/bin/env bash
set -euo pipefail

echo "[SmartPark] Starting Gunicorn and Nginx..."
systemctl enable gunicorn
systemctl restart gunicorn
systemctl enable nginx
systemctl restart nginx

sleep 2
systemctl is-active --quiet gunicorn
systemctl is-active --quiet nginx

echo "[SmartPark] Verifying local health check..."
curl -fsS http://127.0.0.1/api/health
echo ""
echo "[SmartPark] Services started and healthy."
