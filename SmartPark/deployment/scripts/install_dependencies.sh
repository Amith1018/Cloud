#!/usr/bin/env bash
set -euo pipefail

# SmartPark EC2 Dependency & Application Setup Script
# Note: For private-subnet EC2 instances without a NAT Gateway, pre-bake these
# system packages and Python wheels into a golden AMI or use an internal mirror.

APP_DIR="/opt/smartpark"
BACKEND_DIR="${APP_DIR}/backend"
LOG_DIR="/var/log/smartpark"

echo "[SmartPark] Preparing directories and log paths..."
mkdir -p "${BACKEND_DIR}" "${LOG_DIR}"
chown -R ubuntu:www-data "${APP_DIR}" "${LOG_DIR}"

if command -v apt-get >/dev/null 2>&1; then
  echo "[SmartPark] Checking required OS packages (python3-venv, nginx)..."
  apt-get update -y || echo "[Warn] Package index update skipped (check offline/AMI mode)."
  apt-get install -y python3 python3-venv python3-pip nginx || true
fi

if [ ! -d "${BACKEND_DIR}/.venv" ]; then
  echo "[SmartPark] Creating Python virtual environment..."
  python3 -m venv "${BACKEND_DIR}/.venv"
fi

echo "[SmartPark] Installing Python requirements..."
"${BACKEND_DIR}/.venv/bin/python" -m pip install --upgrade pip
"${BACKEND_DIR}/.venv/bin/python" -m pip install -r "${BACKEND_DIR}/requirements.txt"

echo "[SmartPark] Installing systemd and Nginx configurations..."
cp "${APP_DIR}/deployment/gunicorn.service" /etc/systemd/system/gunicorn.service
cp "${APP_DIR}/deployment/nginx.conf" /etc/nginx/sites-available/smartpark
ln -sf /etc/nginx/sites-available/smartpark /etc/nginx/sites-enabled/smartpark
rm -f /etc/nginx/sites-enabled/default

nginx -t
systemctl daemon-reload
echo "[SmartPark] Dependency setup complete."
