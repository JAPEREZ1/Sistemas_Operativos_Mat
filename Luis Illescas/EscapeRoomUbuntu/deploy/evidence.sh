#!/usr/bin/env bash
# Salidas reales para el informe. No muestra claves ni el archivo de entorno.
set -eu
echo '=== Fecha e identidad del servidor ==='
date -Iseconds
hostnamectl
echo '=== Red ==='
ip -br a
ip route
echo '=== Servicio del juego ==='
systemctl status tuxito-escape --no-pager --full
systemctl is-enabled tuxito-escape nginx
echo '=== Firewall ==='
sudo ufw status verbose
echo '=== Usuario y permisos ==='
id tuxito-escape
sudo stat -c '%a %U:%G %n' /etc/tuxito-escape.env /var/lib/tuxito-escape
echo '=== Puertos ==='
sudo ss -tlnp
echo '=== Salud ==='
curl --fail --silent http://127.0.0.1/api/health
echo
echo '=== Arranque del sistema ==='
uptime -s
