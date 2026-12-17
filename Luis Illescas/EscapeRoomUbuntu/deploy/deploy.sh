#!/usr/bin/env bash
# Ejecutar dentro de Ubuntu: sudo bash deploy/deploy.sh
set -Eeuo pipefail
umask 027
[[ $EUID -eq 0 ]] || { echo 'Ejecuta: sudo bash deploy/deploy.sh'; exit 1; }
SOURCE_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
APP_DIR=/opt/tuxito-escape
APP_USER=tuxito-escape
if [[ -z ${APP_PORT:-} && -f /etc/tuxito-escape.env ]]; then
    APP_PORT="$(sed -n 's/^PORT=\([0-9]*\)$/\1/p' /etc/tuxito-escape.env)"
fi
APP_PORT="${APP_PORT:-8000}"
if ss -ltnH "( sport = :${APP_PORT} )" | grep -q .; then
    if [[ $APP_PORT == 8000 ]] && ! ss -ltnH '( sport = :8010 )' | grep -q .; then
        APP_PORT=8010
        echo 'El puerto interno 8000 está ocupado; el juego usará 127.0.0.1:8010. El acceso de los jugadores seguirá siendo HTTP por el puerto 80.'
    elif ! systemctl is-active --quiet tuxito-escape; then
        echo "El puerto ${APP_PORT} ya está ocupado. Revisa con ss -tlnp antes de desplegar."
        exit 1
    fi
fi
[[ $APP_PORT =~ ^[0-9]+$ ]] && (( APP_PORT >= 1024 && APP_PORT <= 65535 )) || { echo 'APP_PORT no es válido.'; exit 1; }

if [[ ${SKIP_PACKAGES:-0} == 1 ]]; then
    for dependency in nginx ufw sqlite3 curl openssl python3; do
        command -v "$dependency" >/dev/null || { echo "Falta ${dependency}; ejecuta el instalador sin SKIP_PACKAGES."; exit 1; }
    done
    echo 'Se utilizan las dependencias ya instaladas. El entorno virtual se verifica al crearlo.'
else
    apt-get update
    apt-get -o DPkg::Lock::Timeout=180 install -y nginx ufw sqlite3 curl openssl python3 python3-venv
fi
if ! id "$APP_USER" >/dev/null 2>&1; then
    useradd --system --no-create-home --shell /usr/sbin/nologin "$APP_USER"
fi
install -d -m 0750 -o root -g "$APP_USER" "$APP_DIR"
install -m 0640 -o root -g "$APP_USER" "$SOURCE_DIR/app.py" "$SOURCE_DIR/challenges.py" "$SOURCE_DIR/requirements.txt" "$APP_DIR/"
cp -r -- "$SOURCE_DIR/templates" "$SOURCE_DIR/static" "$APP_DIR/"
python3 -m venv "$APP_DIR/venv"
"$APP_DIR/venv/bin/pip" install --disable-pip-version-check -r "$APP_DIR/requirements.txt"
chown -R "root:$APP_USER" "$APP_DIR"
chmod -R u=rwX,g=rX,o= "$APP_DIR"

if [[ ! -f /etc/tuxito-escape.env ]]; then
    if [[ -z ${CLAVE_ADMIN:-} ]]; then
        read -r -s -p 'Elige la clave del panel (12 o más caracteres, letras, números o _@.!-): ' CLAVE_ADMIN </dev/tty
        echo >/dev/tty
    fi
    [[ $CLAVE_ADMIN =~ ^[A-Za-z0-9_@.!-]{12,128}$ ]] || { echo 'Clave no válida. Vuelve a ejecutar el despliegue con una clave de 12 o más caracteres permitidos.'; exit 1; }
    DURATION="${DURACION_MIN:-40}"
    [[ $DURATION =~ ^[0-9]+$ ]] && (( DURATION >= 1 && DURATION <= 180 )) || { echo 'DURACION_MIN debe ser de 1 a 180.'; exit 1; }
    install -m 0600 -o root -g root /dev/null /etc/tuxito-escape.env
    {
        printf 'SECRET_KEY=%s\n' "$(openssl rand -hex 32)"
        printf 'CLAVE_ADMIN=%s\n' "$CLAVE_ADMIN"
        printf 'DURACION_MIN=%s\n' "$DURATION"
        printf 'DB_PATH=/var/lib/tuxito-escape/juego.db\n'
        printf 'PORT=%s\n' "$APP_PORT"
    } > /etc/tuxito-escape.env
    unset CLAVE_ADMIN
fi
chmod 0600 /etc/tuxito-escape.env
chown root:root /etc/tuxito-escape.env
sed -i "s/^PORT=.*/PORT=${APP_PORT}/" /etc/tuxito-escape.env

cat > /etc/systemd/system/tuxito-escape.service <<EOF
[Unit]
Description=Tuxito Escape de Isla Ubuntu
After=network.target

[Service]
User=tuxito-escape
Group=tuxito-escape
WorkingDirectory=/opt/tuxito-escape
EnvironmentFile=/etc/tuxito-escape.env
StateDirectory=tuxito-escape
StateDirectoryMode=0700
ExecStart=/opt/tuxito-escape/venv/bin/gunicorn --workers 2 --threads 4 --timeout 30 --bind 127.0.0.1:${APP_PORT} --access-logfile - --error-logfile - app:app
Restart=always
RestartSec=3
NoNewPrivileges=true
PrivateTmp=true
UMask=0077

[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemctl enable --now tuxito-escape
systemctl restart tuxito-escape
for attempt in {1..15}; do
    if curl --fail --silent "http://127.0.0.1:${APP_PORT}/api/health" >/dev/null; then break; fi
    sleep 1
done
curl --fail --silent "http://127.0.0.1:${APP_PORT}/api/health"
echo

BACKUP_DIR="/var/backups/tuxito-escape/nginx-$(date +%Y%m%d-%H%M%S)"
install -d -m 0700 "$BACKUP_DIR/sites-enabled"
cat > /etc/nginx/sites-available/tuxito-escape <<'NGINX'
server {
    listen 80 default_server;
    listen [::]:80 default_server;
    server_name _;
    client_max_body_size 16k;
    location / {
        proxy_pass http://127.0.0.1:APP_PORT;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_read_timeout 35s;
    }
}
NGINX
sed -i "s/APP_PORT/${APP_PORT}/g" /etc/nginx/sites-available/tuxito-escape
# La actividad publica este juego en http://IP. Se guardan los sitios previos para poder restaurarlos.
for entry in /etc/nginx/sites-enabled/*; do
    [[ -e $entry || -L $entry ]] || continue
    [[ $entry == /etc/nginx/sites-enabled/* ]] || exit 1
    mv -- "$entry" "$BACKUP_DIR/sites-enabled/"
done
restore_nginx() {
    rm -f -- /etc/nginx/sites-enabled/tuxito-escape
    for entry in "$BACKUP_DIR/sites-enabled/"*; do
        [[ -e $entry || -L $entry ]] || continue
        cp -a -- "$entry" /etc/nginx/sites-enabled/
    done
    nginx -t && systemctl reload nginx || true
}
trap 'rc=$?; restore_nginx; exit "$rc"' ERR
ln -s /etc/nginx/sites-available/tuxito-escape /etc/nginx/sites-enabled/tuxito-escape
nginx -t
systemctl enable nginx
systemctl restart nginx
trap - ERR

ufw allow OpenSSH || ufw allow 22/tcp
ufw allow 80/tcp
ufw --force enable
curl --fail --silent http://127.0.0.1/api/health
echo
systemctl is-active tuxito-escape nginx
echo 'IP actual del servidor:'
hostname -I
echo 'Firewall:'
ufw status
echo "Desplegado. Sitios anteriores respaldados en ${BACKUP_DIR}."
echo 'Falta comprobar IP fija, acceso desde otro equipo y recuperación después de reiniciar.'
