#!/usr/bin/env bash
# Fija la IP 192.168.1.155 con netplan y guarda las evidencias en ~/capturas.txt. Uso: sudo bash fijar-ip.sh
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Ejecuta con sudo"; exit 1; }
IFACE=enp0s3; IP=192.168.1.155/24; GW=192.168.1.1
F=/etc/netplan/00-installer-config.yaml
cp -a "$F" "/root/netplan.bak.$(date +%s)"
cat > "$F" <<YAML
network:
  version: 2
  ethernets:
    $IFACE:
      dhcp4: false
      addresses: [$IP]
      routes:
        - to: default
          via: $GW
      nameservers:
        addresses: [8.8.8.8, 1.1.1.1]
YAML
chmod 600 "$F"
netplan generate
netplan apply
sleep 3
OUT=/home/alexander/capturas.txt
{
  echo "### ip a (enp0s3)"; ip -4 a show $IFACE
  echo; echo "### ip route"; ip route | grep default
  echo; echo "### systemctl status kernelpanic"; systemctl status kernelpanic --no-pager | head -n 14
  echo; echo "### systemctl status nginx"; systemctl status nginx --no-pager | head -n 8
  echo; echo "### ufw status"; ufw status
  echo; echo "### permisos del archivo de entorno"; ls -l /etc/kernelpanic.env
  echo; echo "### usuario del servicio"; ps -o user,pid,cmd -C node
  echo; echo "### puertos en escucha"; ss -tlnp | grep -E ':(22|80|8001|8080) '
} > "$OUT" 2>&1
chown alexander:alexander "$OUT"
echo "Listo: IP fija aplicada y evidencias en $OUT"
