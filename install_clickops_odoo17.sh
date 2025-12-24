#!/usr/bin/env bash
set -euo pipefail

# =========================
# Odoo 17 setup (Ubuntu 22.04, Python 3.10)
# Layout:
# /home/ubuntu/odoo17/
#   ├── src/                 (Odoo core)
#   ├── clickops-staging/    (Git repo: custom addons)
#   ├── custom-addons/       (optional/empty)
#   ├── data/
#   ├── logs/
#   ├── venv/
#   └── odoo.conf
# =========================

ODOO_BASE="/home/ubuntu/odoo17"
ODOO_SRC="$ODOO_BASE/src"
STAGING_DIR="$ODOO_BASE/clickops-staging"
VENV_DIR="$ODOO_BASE/venv"
CONF_FILE="$ODOO_BASE/odoo.conf"
SERVICE_FILE="/etc/systemd/system/odoo17.service"

# ---- Optional: set these env vars before running the script ----
# export CLICKOPS_STAGING_REPO="git@github.com:YOURORG/clickops-staging.git"   # or https://...
# export DB_NAME="clickops"
# export DB_USER="odoo17"
# export DB_PASS="A@SgfrFgJWAz4Xr@2098"
# export ADMIN_PASS="clickops_admin"
# export XMLRPC_PORT="8069"
# export LONGPOLLING_PORT="8072"

CLICKOPS_STAGING_REPO="${CLICKOPS_STAGING_REPO:-}"
DB_NAME="${DB_NAME:-clickops}"
DB_USER="${DB_USER:-odoo17}"
DB_PASS="${DB_PASS:-A@SgfrFgJWAz4Xr@2098}"
ADMIN_PASS="${ADMIN_PASS:-clickops_admin}"
XMLRPC_PORT="${XMLRPC_PORT:-8069}"
LONGPOLLING_PORT="${LONGPOLLING_PORT:-8072}"

echo "[1/10] Installing system dependencies..."
sudo apt-get update
sudo apt-get install -y \
  git curl ca-certificates build-essential \
  python3 python3-venv python3-dev libffi-dev libssl-dev \
  libpq-dev \
  libsasl2-dev libldap2-dev \
  nodejs npm \
  wkhtmltopdf || true

echo "[2/10] Installing node tools (less/rtlcss)..."
sudo npm install -g less less-plugin-clean-css rtlcss

echo "[3/10] Creating directory structure under $ODOO_BASE ..."
sudo mkdir -p "$ODOO_BASE"/{custom-addons,data,logs}
sudo chown -R ubuntu:ubuntu "$ODOO_BASE"

echo "[4/10] Cloning Odoo 17 core into src/ (if missing)..."
if [[ ! -d "$ODOO_SRC/.git" ]]; then
  git clone --depth 1 --branch 17.0 https://github.com/odoo/odoo.git "$ODOO_SRC"
else
  echo " - Odoo core already exists. Skipping clone."
fi

echo "[5/10] Preparing clickops-staging repo directory..."
if [[ -d "$STAGING_DIR/.git" ]]; then
  echo " - clickops-staging already exists as a git repo. Skipping clone."
else
  if [[ -n "$CLICKOPS_STAGING_REPO" ]]; then
    git clone "$CLICKOPS_STAGING_REPO" "$STAGING_DIR"
  else
    echo " - No CLICKOPS_STAGING_REPO provided; creating empty staging dir."
    mkdir -p "$STAGING_DIR"
  fi
fi

echo "[6/10] Creating Python venv..."
if [[ ! -d "$VENV_DIR" ]]; then
  python3 -m venv "$VENV_DIR"
fi

# shellcheck disable=SC1090
source "$VENV_DIR/bin/activate"
python --version
pip install --upgrade pip setuptools wheel

echo "[7/10] Fixing gevent/greenlet pins for Python 3.10 (Ubuntu 22.04)..."
# Patch requirements to avoid gevent 21.8.0 / greenlet 1.1.2 on py3.10
REQ_FILE="$ODOO_SRC/requirements.txt"

if grep -q "gevent==21.8.0" "$REQ_FILE"; then
  sed -i "s/gevent==21.8.0 *; *sys_platform != 'win32' and python_version == '3.10'/gevent==22.10.2 ; sys_platform != 'win32' and python_version == '3.10'/" "$REQ_FILE"
fi

if grep -q "greenlet==1.1.2" "$REQ_FILE"; then
  sed -i "s/greenlet==1.1.2 *; *sys_platform != 'win32' and python_version == '3.10'/greenlet==2.0.2 ; sys_platform != 'win32' and python_version == '3.10'/" "$REQ_FILE"
fi

# Install the correct versions explicitly first
pip uninstall -y gevent greenlet cython >/dev/null 2>&1 || true
rm -rf ~/.cache/pip || true
pip install greenlet==2.0.2
pip install gevent==22.10.2

echo "[8/10] Installing Odoo python requirements..."
pip install -r "$REQ_FILE"

echo "[9/10] Writing Odoo config to $CONF_FILE ..."
cat > "$CONF_FILE" <<EOF
[options]

addons_path = $ODOO_SRC/addons,$STAGING_DIR
data_dir = $ODOO_BASE/data
logfile = $ODOO_BASE/logs/odoo.log

db_user = $DB_USER
db_password = $DB_PASS
db_host = 127.0.0.1
db_port = 5432
db_name = $DB_NAME

xmlrpc_interface = 0.0.0.0
xmlrpc_port = $XMLRPC_PORT
longpolling_port = $LONGPOLLING_PORT
proxy_mode = True

admin_passwd = $ADMIN_PASS
limit_time_cpu = 600
limit_time_real = 1200
EOF

chmod 640 "$CONF_FILE"
sudo chown ubuntu:ubuntu "$CONF_FILE"

echo "[10/10] Creating systemd service: odoo17..."
sudo tee "$SERVICE_FILE" >/dev/null <<EOF
[Unit]
Description=Odoo 17
After=network.target postgresql.service
Requires=postgresql.service

[Service]
Type=simple
User=ubuntu
Group=ubuntu
WorkingDirectory=$ODOO_BASE
ExecStart=$VENV_DIR/bin/python3 $ODOO_SRC/odoo-bin -c $CONF_FILE
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable odoo17
sudo systemctl restart odoo17 || sudo systemctl start odoo17

echo "========================================"
echo "Done."
echo "Odoo config: $CONF_FILE"
echo "Odoo service: odoo17"
echo
echo "Check status:"
echo "  sudo systemctl status odoo17 -l"
echo
echo "Follow logs:"
echo "  tail -f $ODOO_BASE/logs/odoo.log"
echo "  journalctl -u odoo17 -f"
echo
echo "Open:"
echo "  http://SERVER_IP:$XMLRPC_PORT"
echo "========================================"
