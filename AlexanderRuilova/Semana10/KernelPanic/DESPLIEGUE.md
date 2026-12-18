# Despliegue de Kernel Panic en Ubuntu Server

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
Copia `server.js`, `retos.js`, `public/` y `deploy/` (no copies `data/` ni `dev.ps1`).
```bash
scp -r server.js retos.js public deploy usuario@IP_DEL_SERVIDOR:~/kernelpanic/
```

## 3. Instalar (en el servidor)
El script instala Node 22, crea el usuario `kernelpanic`, el archivo de entorno, el servicio, Nginx y ufw. Pide la clave de admin sin mostrarla.
```bash
cd ~/kernelpanic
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

Pendiente: captura del juego abierto desde el celular y prueba de `sudo reboot`.

## 7. Cambio de red (llevar el servidor al instituto)
La IP fija solo sirve en el rango de la red donde se configuró. En otra red hay que cambiarla:
1. En la consola del servidor, con un cable o wifi conectado a la nueva red, mirar el rango: `ip route` (si no hay red, ver `ip a`).
2. Opción rápida, tomar IP automática: editar `/etc/netplan/00-installer-config.yaml` y dejar `dhcp4: true` (quitar `addresses`, `routes` y `nameservers`), luego `sudo netplan apply` y `hostname -I`.
3. Opción con IP fija: usar una IP libre de ese rango (pedirla al docente), con su puerta de enlace, y repetir `sudo netplan apply`.
4. Si el servidor es una máquina virtual de VirtualBox, el adaptador debe estar en **Adaptador puente** (Bridged) sobre la interfaz que tenga conexión a esa red.
5. Abrir `http://NUEVA_IP/` desde otro equipo para comprobar. El servicio arranca solo; no hay que reinstalar nada.
