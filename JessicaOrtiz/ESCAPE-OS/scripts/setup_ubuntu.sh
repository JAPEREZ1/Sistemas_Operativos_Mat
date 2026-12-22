#!/usr/bin/env bash
# ============================================================================
# ESCAPE OS - Instalación automática en Ubuntu Server 22.04 LTS o posterior.
#
# Uso:
#   sudo bash scripts/setup_ubuntu.sh
#
# El script:
#   1. Instala Python, Nginx, UFW y utilidades.
#   2. Crea el usuario de servicio sin privilegios "escapeos".
#   3. Copia la aplicación a /opt/escape-os y crea el entorno virtual.
#   4. Prepara la base de datos persistente en /var/lib/escapeos.
#   5. Genera /etc/escape-os/escapeos.env (permisos 600) con SECRET_KEY aleatoria
#      y el hash de la contraseña administrativa que se pide por teclado.
#   6. Instala el servicio systemd y el sitio Nginx (puerto 80 -> 127.0.0.1:8000).
#   7. Activa UFW permitiendo solo SSH y HTTP.
#
# La IP fija se configura aparte con Netplan (ver deploy/netplan-example.yaml).
# ============================================================================
set -euo pipefail

APP_USER="escapeos"
APP_DIR="/opt/escape-os"
DATA_DIR="/var/lib/escapeos"
ENV_DIR="/etc/escape-os"
ENV_FILE="$ENV_DIR/escapeos.env"
SERVICE_NAME="escape-os.service"
NGINX_SITE="/etc/nginx/sites-available/escape-os"
SOURCE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

if [[ $EUID -ne 0 ]]; then
  echo "ERROR: ejecuta este script como root: sudo bash scripts/setup_ubuntu.sh"
  exit 1
fi

echo "==> [1/9] Instalando paquetes necesarios"
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y python3 python3-venv python3-pip nginx ufw rsync curl

echo "==> [2/9] Creando usuario de servicio sin privilegios ($APP_USER)"
if ! id -u "$APP_USER" >/dev/null 2>&1; then
  useradd --system --home-dir "$DATA_DIR" --shell /usr/sbin/nologin "$APP_USER"
fi

echo "==> [3/9] Copiando la aplicación a $APP_DIR"
mkdir -p "$APP_DIR"
rsync -a --delete \
  --exclude '.venv' --exclude 'venv' --exclude '__pycache__' --exclude 'instance' \
  --exclude '.env' --exclude '*.zip' --exclude '.git' --exclude '.pytest_cache' \
  --exclude '*.db' --exclude '*.db-wal' --exclude '*.db-shm' \
  "$SOURCE_DIR"/ "$APP_DIR"/
chown -R root:"$APP_USER" "$APP_DIR"
chmod -R u=rwX,g=rX,o= "$APP_DIR"
# Nginx (usuario www-data) solo necesita leer los archivos estáticos.
chgrp -R www-data "$APP_DIR/static"
chmod o+x "$APP_DIR"
find "$APP_DIR/static" -type d -exec chmod o+x {} +
chmod 755 "$APP_DIR/scripts/setup_ubuntu.sh" "$APP_DIR/scripts/run_local.sh" \
  "$APP_DIR/scripts/init_db.py" "$APP_DIR/scripts/generate_admin_hash.py" 2>/dev/null || true

echo "==> [4/9] Creando entorno virtual e instalando dependencias"
python3 -m venv "$APP_DIR/venv"
"$APP_DIR/venv/bin/pip" install --quiet --upgrade pip
"$APP_DIR/venv/bin/pip" install --quiet -r "$APP_DIR/requirements.txt"

echo "==> [5/9] Preparando el directorio de datos persistentes ($DATA_DIR)"
mkdir -p "$DATA_DIR"
chown -R "$APP_USER":"$APP_USER" "$DATA_DIR"
chmod 750 "$DATA_DIR"

echo "==> [6/9] Generando el archivo de entorno protegido ($ENV_FILE)"
mkdir -p "$ENV_DIR"
chmod 700 "$ENV_DIR"
if [[ ! -f "$ENV_FILE" ]]; then
  SECRET_KEY="$(python3 -c 'import secrets; print(secrets.token_hex(32))')"
  read -r -s -p "Contraseña para el panel administrativo (mínimo 8 caracteres): " ADMIN_PASSWORD; echo
  read -r -s -p "Repite la contraseña: " ADMIN_PASSWORD_2; echo
  if [[ ${#ADMIN_PASSWORD} -lt 8 || "$ADMIN_PASSWORD" != "$ADMIN_PASSWORD_2" ]]; then
    echo "ERROR: la contraseña debe tener al menos 8 caracteres y coincidir en ambos intentos."
    exit 1
  fi
  ADMIN_HASH="$(printf '%s' "$ADMIN_PASSWORD" | "$APP_DIR/venv/bin/python" "$APP_DIR/scripts/generate_admin_hash.py")"
  unset ADMIN_PASSWORD ADMIN_PASSWORD_2
  cat > "$ENV_FILE" <<EOF
# Archivo de entorno de ESCAPE OS (generado por scripts/setup_ubuntu.sh)
SECRET_KEY=$SECRET_KEY
ADMIN_PASSWORD_HASH=$ADMIN_HASH
GAME_DURATION_MINUTES=40
DATABASE_PATH=$DATA_DIR/escapeos.db
APP_HOST=127.0.0.1
APP_PORT=8000
EOF
else
  echo "El archivo $ENV_FILE ya existe: se conserva su contenido."
fi
chown root:root "$ENV_FILE"
chmod 600 "$ENV_FILE"

echo "==> [7/9] Inicializando la base de datos"
sudo -u "$APP_USER" env DATABASE_PATH="$DATA_DIR/escapeos.db" \
  "$APP_DIR/venv/bin/python" "$APP_DIR/scripts/init_db.py"

echo "==> [8/9] Instalando el servicio systemd y el sitio Nginx"
install -m 644 "$APP_DIR/deploy/escape-os.service" "/etc/systemd/system/$SERVICE_NAME"
install -m 644 "$APP_DIR/deploy/nginx-escape-os.conf" "$NGINX_SITE"
ln -sf "$NGINX_SITE" /etc/nginx/sites-enabled/escape-os
rm -f /etc/nginx/sites-enabled/default
nginx -t
systemctl daemon-reload
systemctl enable "$SERVICE_NAME"
systemctl restart "$SERVICE_NAME"
systemctl enable nginx
systemctl reload nginx

echo "==> [9/9] Configurando el firewall UFW (SSH y HTTP)"
ufw default deny incoming
ufw default allow outgoing
ufw allow OpenSSH || ufw allow 22/tcp
ufw allow 80/tcp
ufw --force enable

IP="$(hostname -I | awk '{print $1}')"
echo
echo "============================================================"
echo " ESCAPE OS instalado correctamente."
echo " Juego:      http://$IP"
echo " Panel admin: http://$IP/admin"
echo " Servicio:   systemctl status $SERVICE_NAME"
echo " Registros:  journalctl -u $SERVICE_NAME -f"
echo " Base datos: $DATA_DIR/escapeos.db"
echo "============================================================"
