#!/usr/bin/env bash
# Uso (desde la carpeta del proyecto copiada al servidor):  sudo bash deploy/instalar.sh
# Pide la clave de admin sin mostrarla y genera SECRET_KEY aleatoria. No guarda nada en el código.
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Ejecuta con sudo"; exit 1; }
RAIZ="$(cd "$(dirname "$0")/.." && pwd)"

echo "== 1. Node.js 22 =="
if ! command -v node >/dev/null || [ "$(node -p 'process.versions.node.split(".")[0]')" -lt 22 ]; then
  apt-get update && apt-get install -y curl ca-certificates
  curl -fsSL https://deb.nodesource.com/setup_22.x | bash -
  apt-get install -y nodejs
fi
node -v

echo "== 2. Usuario sin privilegios y código =="
id kernelpanic >/dev/null 2>&1 || useradd --system --home /opt/kernelpanic --shell /usr/sbin/nologin kernelpanic
mkdir -p /opt/kernelpanic
cp -r "$RAIZ"/server.js "$RAIZ"/retos.js "$RAIZ"/public /opt/kernelpanic/
chown -R root:kernelpanic /opt/kernelpanic && chmod -R g+rX,o-rwx /opt/kernelpanic

echo "== 3. Archivo de entorno (chmod 600) =="
if [ ! -f /etc/kernelpanic.env ]; then
  read -r -s -p "Clave del panel admin: " CLAVE; echo
  [ -n "$CLAVE" ] || { echo "Clave vacía"; exit 1; }
  umask 077
  {
    echo "SECRET_KEY=$(openssl rand -hex 32)"
    echo "CLAVE_ADMIN=$CLAVE"
    echo "DURACION_MIN=10"
    echo "DB_PATH=/var/lib/kernelpanic/juego.db"
    echo "PORT=8001"
    echo "HOST=127.0.0.1"
  } > /etc/kernelpanic.env
fi
chown root:root /etc/kernelpanic.env && chmod 600 /etc/kernelpanic.env

echo "== 4. Servicio systemd =="
cp "$RAIZ/deploy/kernelpanic.service" /etc/systemd/system/kernelpanic.service
systemctl daemon-reload
systemctl enable --now kernelpanic
systemctl restart kernelpanic

echo "== 5. Nginx =="
apt-get install -y nginx
cp "$RAIZ/deploy/nginx-kernelpanic.conf" /etc/nginx/sites-available/kernelpanic
ln -sf /etc/nginx/sites-available/kernelpanic /etc/nginx/sites-enabled/kernelpanic
rm -f /etc/nginx/sites-enabled/default
nginx -t && systemctl enable --now nginx && systemctl reload nginx

echo "== 6. Firewall (solo SSH y HTTP) =="
apt-get install -y ufw
ufw allow OpenSSH
ufw allow 80/tcp
ufw --force enable

echo "== Listo =="
systemctl --no-pager status kernelpanic | head -n 8
ufw status
