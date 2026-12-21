# Despliegue de Kernel Panic en Ubuntu Server

Alumno: Alexander Ruilova · Sistemas Operativos · Juego: Kernel Panic (código en `AlexanderRuilova/Semana10/KernelPanic/`)

Juego individual (Quiz-pelea de comandos Linux) con Node.js + SQLite, detrás de Nginx, como servicio systemd.

## Arquitectura
Navegador → Nginx (puerto 80) → Node en `127.0.0.1:8001` → SQLite en `/var/lib/kernelpanic/juego.db`.
En el mismo servidor hay otro proyecto (stockly) que usaba el 80 y el 8000; se movió a `:8080` con `deploy/arreglar.sh`.
La clave de admin y `SECRET_KEY` viven solo en `/etc/kernelpanic.env` (chmod 600), nunca en el código.

## 1. IP fija (netplan)
Reemplaza interfaz, IP, puerta de enlace y DNS por los de tu red (`ip a` y `ip route` te los muestran).
```bash
sudo nano /etc/netplan/00-installer-config.yaml
```
```yaml
network:
  version: 2
  ethernets:
    enp0s3:
      dhcp4: false
      addresses: [192.168.1.50/24]
      routes:
        - to: default
          via: 192.168.1.1
      nameservers:
        addresses: [8.8.8.8, 1.1.1.1]
```
```bash
sudo netplan apply
ip a
```

## 2. Copiar el proyecto al servidor (desde tu PC)
Copia `server.js`, `retos.js`, `public/` y la carpeta `deploy/` con los archivos del anexo (no copies `data/`).
```bash
scp -r server.js retos.js public deploy alexander@192.168.1.155:
```

## 3. Instalar (en el servidor)
El script instala Node 22, crea el usuario `kernelpanic`, el archivo de entorno, el servicio, Nginx y ufw. Pide la clave de admin sin mostrarla.
```bash
sudo bash deploy/instalar.sh
```
Requiere internet en el servidor solo para instalar paquetes (Node, Nginx, ufw). El juego en sí no usa internet.

## 4. Comandos que hace el script (para documentar)
```bash
# usuario sin privilegios y código
sudo useradd --system --home /opt/kernelpanic --shell /usr/sbin/nologin kernelpanic
sudo cp -r server.js retos.js public /opt/kernelpanic/

# variables de entorno con permisos 600
sudo ls -l /etc/kernelpanic.env          # -rw------- root root

# servicio
sudo systemctl daemon-reload
sudo systemctl enable --now kernelpanic
systemctl status kernelpanic

# nginx
sudo nginx -t && sudo systemctl reload nginx

# firewall: solo SSH y HTTP
sudo ufw allow OpenSSH
sudo ufw allow 80/tcp
sudo ufw enable
sudo ufw status
```

## 5. Verificación
```bash
curl -I http://localhost            # desde el servidor
curl http://192.168.1.155/api/ranking   # desde otro equipo
sudo reboot
# tras reiniciar:
systemctl status kernelpanic nginx
```
Admin: `http://IP_DEL_SERVIDOR/admin` (ranking, CSV y borrado de partidas).

## 6. Evidencias tomadas en el servidor (192.168.1.155)
Salida real de `deploy/fijar-ip.sh` (guardada en `deploy/capturas-servidor.txt`):

```
### ip a (enp0s3)
2: enp0s3: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500 qdisc pfifo_fast state UP group default qlen 1000
    altname enx080027ea68ce
    inet 192.168.1.155/24 brd 192.168.1.255 scope global enp0s3
       valid_lft forever preferred_lft forever

### ip route
default via 192.168.1.1 dev enp0s3 proto static 

### systemctl status kernelpanic
● kernelpanic.service - Kernel Panic - juego de comandos Linux
     Loaded: loaded (/etc/systemd/system/kernelpanic.service; enabled; preset: enabled)
     Active: active (running) since Thu 2026-12-10 20:04:46 UTC; 2min 4s ago
 Invocation: 3707e4bde2a94921a7802faabb637933
   Main PID: 5243 (node)
      Tasks: 11 (limit: 1888)
     Memory: 19.1M (peak: 20.4M)
        CPU: 540ms
     CGroup: /system.slice/kernelpanic.service
             └─5243 /usr/bin/node /opt/kernelpanic/server.js

dic 10 20:04:46 server-Alexander systemd[1]: Started kernelpanic.service - Kernel Panic - juego de comandos Linux.
dic 10 20:04:47 server-Alexander node[5243]: (node:5243) ExperimentalWarning: SQLite is an experimental feature and might change at any time
dic 10 20:04:47 server-Alexander node[5243]: (Use `node --trace-warnings ...` to show where the warning was created)

### systemctl status nginx
● nginx.service - A high performance web server and a reverse proxy server
     Loaded: loaded (/usr/lib/systemd/system/nginx.service; enabled; preset: enabled)
     Active: active (running) since Thu 2026-12-10 15:35:25 UTC; 4h 31min ago
 Invocation: 7d0b1642f42b4ceba70b651995405aed
       Docs: man:nginx(8)
   Main PID: 1120 (nginx)
      Tasks: 3 (limit: 1888)
     Memory: 4.9M (peak: 7.7M)

### ufw status
Status: active

To                         Action      From
--                         ------      ----
22/tcp                     ALLOW       Anywhere                  
80/tcp                     ALLOW       Anywhere                  
OpenSSH                    ALLOW       Anywhere                  
8080/tcp                   ALLOW       Anywhere                  
22/tcp (v6)                ALLOW       Anywhere (v6)             
80/tcp (v6)                ALLOW       Anywhere (v6)             
OpenSSH (v6)               ALLOW       Anywhere (v6)             
8080/tcp (v6)              ALLOW       Anywhere (v6)             


### permisos del archivo de entorno
-rw------- 1 root root 177 Dec 10 20:04 /etc/kernelpanic.env

### usuario del servicio
USER         PID CMD
kernelp+    5243 /usr/bin/node /opt/kernelpanic/server.js

### puertos en escucha
LISTEN 0      511        127.0.0.1:8001      0.0.0.0:*    users:(("node",pid=5243,fd=24))                                                         
LISTEN 0      511          0.0.0.0:8080      0.0.0.0:*    users:(("nginx",pid=5250,fd=8),("nginx",pid=5248,fd=8),("nginx",pid=1120,fd=8))         
LISTEN 0      4096         0.0.0.0:22        0.0.0.0:*    users:(("sshd",pid=1186,fd=3),("systemd",pid=1,fd=264))                                 
LISTEN 0      511          0.0.0.0:80        0.0.0.0:*    users:(("nginx",pid=5250,fd=5),("nginx",pid=5248,fd=5),("nginx",pid=1120,fd=5))         
LISTEN 0      4096            [::]:22           [::]:*    users:(("sshd",pid=1186,fd=4),("systemd",pid=1,fd=269))                                 
LISTEN 0      511             [::]:80           [::]:*    users:(("nginx",pid=5250,fd=12),("nginx",pid=5248,fd=12),("nginx",pid=1120,fd=12))
```

Resultado: IP fija `192.168.1.155` (ruta `proto static`), servicio activo y habilitado, ejecutándose como usuario `kernelpanic` (no root), `/etc/kernelpanic.env` con `-rw-------`, ufw solo con SSH, 80 y 8080.

Pendiente: captura del juego abierto desde el celular y prueba de `sudo reboot`. Las evidencias de la sección 6 se tomaron en la red de casa (192.168.1.155); la sección 7 documenta el cambio al instituto.

## 7. Red del instituto (IP fija actual)
El servidor se llevó al instituto y se fijó su IP en esa red (verificado el 18/12/2026). Datos de la red: máscara /23, puerta de enlace `192.168.20.1`.

| | Casa | Instituto (actual) |
|---|---|---|
| IP del servidor | 192.168.1.155/24 | **192.168.20.29/23** |
| Puerta de enlace | 192.168.1.1 | 192.168.20.1 |

Pasos realizados:
1. En VirtualBox, el adaptador de red de la máquina virtual está en **Adaptador puente** sobre la tarjeta wifi del equipo.
2. Se pasó a IP automática para tomar una del instituto (`dhcp4: true`) y se comprobó con `hostname -I`.
3. Se fijó esa IP con netplan usando el script `fijar-ip-instituto.sh` (ver anexo), con respaldo de la configuración anterior en `/root/`.

Comprobación posterior al cambio:
```
inet 192.168.20.29/23 brd 192.168.21.255 scope global enp0s3
default via 192.168.20.1 dev enp0s3 proto static
kernelpanic: active | nginx: active
```
La ruta por defecto pasó de `proto dhcp` a `proto static`, y desde otro equipo de la red el juego respondió con código 200 en `http://192.168.20.29/`.

Acceso para probar el juego: `http://192.168.20.29/` (panel de admin en `/admin`).

Nota: la IP fija se tomó del rango entregado por el DHCP del instituto; si otro equipo recibiera esa misma IP habría un conflicto. La solución es pedir una IP reservada o fuera del rango del DHCP y repetir el paso 3 con ella.

Para volver a otra red: dejar `dhcp4: true` en `/etc/netplan/00-installer-config.yaml`, ejecutar `sudo netplan apply` y ver la IP con `hostname -I`.

## Anexo. Archivos de configuración usados

### deploy/kernelpanic.service (systemd)
```ini
[Unit]
Description=Kernel Panic - juego de comandos Linux
After=network.target

[Service]
Type=simple
User=kernelpanic
Group=kernelpanic
WorkingDirectory=/opt/kernelpanic
EnvironmentFile=/etc/kernelpanic.env
ExecStart=/usr/bin/node /opt/kernelpanic/server.js
Restart=always
RestartSec=3
StateDirectory=kernelpanic
NoNewPrivileges=true
ProtectSystem=full
PrivateTmp=true

[Install]
WantedBy=multi-user.target
```

### deploy/nginx-kernelpanic.conf (Nginx)
```nginx
server {
    listen 80 default_server;
    listen [::]:80 default_server;
    server_name _;

    client_max_body_size 16k;

    location / {
        proxy_pass http://127.0.0.1:8001;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }
}
```

### deploy/instalar.sh
```bash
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
```

### deploy/arreglar.sh (mueve stockly al 8080)
```bash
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
```

### deploy/fijar-ip.sh
```bash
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
```

### deploy/fijar-ip-instituto.sh
```bash
#!/usr/bin/env bash
# Fija 192.168.20.29/23 en la red del instituto. Uso: sudo bash fijar-ip-instituto.sh
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Ejecuta con sudo"; exit 1; }
F=/etc/netplan/00-installer-config.yaml
cp -a "$F" "/root/netplan.casa.bak.$(date +%s)"
cat > "$F" <<YAML
network:
  version: 2
  ethernets:
    enp0s3:
      dhcp4: false
      addresses: [192.168.20.29/23]
      routes:
        - to: default
          via: 192.168.20.1
      nameservers:
        addresses: [9.9.9.9, 1.1.1.2, 8.8.4.4]
YAML
chmod 600 "$F"
netplan generate
netplan apply
sleep 3
ip -4 a show enp0s3 | grep inet
ip route | grep default
```
