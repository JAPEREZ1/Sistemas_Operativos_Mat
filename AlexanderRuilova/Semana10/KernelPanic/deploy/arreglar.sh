#!/usr/bin/env bash
# Pone Kernel Panic en el puerto 80 (interno 8001) y mueve "stockly" al puerto 8080. Uso: sudo bash arreglar.sh
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Ejecuta con sudo"; exit 1; }
D="$(cd "$(dirname "$0")" && pwd)"

# 1. Kernel Panic en 8001 (stockly usa el 8000)
sed -i 's/^PORT=.*/PORT=8001/' /etc/kernelpanic.env
cp "$D/nginx-kernelpanic.conf" /etc/nginx/sites-available/kernelpanic
ln -sf /etc/nginx/sites-available/kernelpanic /etc/nginx/sites-enabled/kernelpanic

# 2. Stockly pasa del 80 al 8080 (respaldo antes de tocar)
for f in /etc/nginx/sites-available/stockly /etc/nginx/sites-enabled/stockly; do
  [ -e "$f" ] && { cp -L "$f" "/root/stockly.nginx.bak" 2>/dev/null || true; break; }
done
sed -i --follow-symlinks 's/listen 80;/listen 8080;/; s/listen \[::\]:80;/listen [::]:8080;/' /etc/nginx/sites-enabled/stockly

# 3. Firewall: SSH, HTTP y 8080 para stockly
ufw allow OpenSSH >/dev/null
ufw allow 80/tcp >/dev/null
ufw allow 8080/tcp >/dev/null
ufw --force enable >/dev/null

nginx -t
systemctl restart kernelpanic
systemctl reload nginx
sleep 2
echo "== kernelpanic: $(systemctl is-active kernelpanic) | nginx: $(systemctl is-active nginx)"
curl -s http://127.0.0.1/api/ranking; echo
