# Despliegue de ESCAPE OS en Ubuntu Server 22.04 LTS o posterior

Guía completa con los comandos reales del proyecto. Sustituye `192.168.1.50` por la IP fija de tu servidor y `ens33` por el nombre real de tu interfaz de red.

Rutas reales que usa el despliegue:

| Elemento | Ruta |
|---|---|
| Proyecto en el servidor | `/opt/escape-os` |
| Entorno virtual (Python) | `/opt/escape-os/venv` |
| Configuración de Gunicorn | `/opt/escape-os/gunicorn.conf.py` |
| Base de datos SQLite (persistente) | `/var/lib/escapeos/escapeos.db` |
| Archivo de entorno (secretos) | `/etc/escape-os/escapeos.env` |
| Servicio systemd | `/etc/systemd/system/escape-os.service` |
| Sitio Nginx | `/etc/nginx/sites-available/escape-os` |
| Usuario del servicio (sin privilegios) | `escapeos` |

> **Opción rápida:** el script `scripts/setup_ubuntu.sh` hace automáticamente los pasos 1 a 11 (pide la contraseña del panel y genera los secretos). Para ejecutarlo:
>
> ```bash
> cd ~/escape-os
> sudo bash scripts/setup_ubuntu.sh
> ```
>
> La IP fija (paso 3) se configura aparte con Netplan. Si prefieres controlar cada paso, sigue la guía completa.

---

## 1. Preparación de Ubuntu Server

Actualiza el sistema e instala los paquetes necesarios:

```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y python3 python3-venv python3-pip nginx ufw rsync curl openssh-server
```

Comprueba las versiones mínimas:

```bash
python3 --version        # 3.10 o posterior
nginx -v
```

## 2. Configuración de red

Comprueba las interfaces y la IP actual:

```bash
ip -br a
ip route
```

Anota el nombre de la interfaz (por ejemplo `ens33` o `enp0s3`) y la puerta de enlace. Si el servidor ya tiene una IP fija asignada, pasa al paso 4.

## 3. Configuración de IP fija (Netplan)

Edita el archivo de Netplan (o crea uno nuevo):

```bash
sudo nano /etc/netplan/00-installer-config.yaml
```

Contenido de ejemplo (copia `deploy/netplan-example.yaml` y ajusta los valores):

```yaml
network:
  version: 2
  renderer: networkd
  ethernets:
    ens33:
      dhcp4: no
      addresses:
        - 192.168.1.50/24
      routes:
        - to: default
          via: 192.168.1.1
      nameservers:
        addresses: [8.8.8.8, 1.1.1.1]
```

Cuida la indentación (dos espacios). Aplica y comprueba:

```bash
sudo netplan try        # pulsa Enter si la conexión sigue funcionando
sudo netplan apply
ip -br a                # debe mostrar 192.168.1.50/24 en ens33
```

## 4. Instalación de dependencias

Los paquetes Python de la aplicación están en `requirements.txt` (Flask, python-dotenv y Gunicorn). Se instalan dentro del entorno virtual en el paso 6. Verifica que los paquetes del sistema están instalados:

```bash
dpkg -l python3 python3-venv nginx ufw | grep '^ii'
```

## 5. Copia del proyecto al servidor

Copia la carpeta `escape-os` al servidor (por ejemplo con `scp` o `rsync` desde tu equipo) y ejecuta desde la carpeta del proyecto:

```bash
sudo useradd --system --home-dir /var/lib/escapeos --shell /usr/sbin/nologin escapeos || true
sudo mkdir -p /opt/escape-os
sudo rsync -a --delete \
  --exclude '.venv' --exclude 'venv' --exclude '__pycache__' --exclude 'instance' \
  --exclude '.env' --exclude '*.zip' --exclude '.git' --exclude '.pytest_cache' \
  --exclude '*.db' --exclude '*.db-wal' --exclude '*.db-shm' \
  ./ /opt/escape-os/
sudo chown -R root:escapeos /opt/escape-os
sudo chmod -R u=rwX,g=rX,o= /opt/escape-os
sudo chgrp -R www-data /opt/escape-os/static
sudo chmod o+x /opt/escape-os
sudo find /opt/escape-os/static -type d -exec chmod o+x {} +
```

- El servicio corre con el usuario `escapeos` (no root).
- `/opt/escape-os` es de solo lectura para `escapeos`; Nginx (`www-data`) solo lee `static/`.

## 6. Configuración de variables de entorno

Crea el entorno virtual e instala dependencias:

```bash
sudo python3 -m venv /opt/escape-os/venv
sudo /opt/escape-os/venv/bin/pip install --upgrade pip
sudo /opt/escape-os/venv/bin/pip install -r /opt/escape-os/requirements.txt
```

Genera la clave de sesiones:

```bash
python3 -c "import secrets; print(secrets.token_hex(32))"
```

Genera el hash de la contraseña del panel administrativo (te la pide dos veces):

```bash
sudo /opt/escape-os/venv/bin/python /opt/escape-os/scripts/generate_admin_hash.py
```

Crea el archivo de entorno:

```bash
sudo mkdir -p /etc/escape-os
sudo chmod 700 /etc/escape-os
sudo nano /etc/escape-os/escapeos.env
```

Contenido (pega tu clave y tu hash; las claves NO se escriben en el código):

```ini
SECRET_KEY=PEGA_AQUI_LA_CLAVE_ALEATORIA
ADMIN_PASSWORD_HASH=PEGA_AQUI_EL_HASH
GAME_DURATION_MINUTES=40
DATABASE_PATH=/var/lib/escapeos/escapeos.db
APP_HOST=127.0.0.1
APP_PORT=8000
```

Protege el archivo:

```bash
sudo chown root:root /etc/escape-os/escapeos.env
sudo chmod 600 /etc/escape-os/escapeos.env
ls -l /etc/escape-os/escapeos.env     # debe mostrar -rw------- root root
```

> Alternativa: en lugar de `ADMIN_PASSWORD_HASH` puedes usar `ADMIN_PASSWORD=...` en el mismo archivo. El hash es la opción recomendada.
> `GAME_DURATION_SECONDS` (mínimo 5) permite fijar el temporizador en segundos; se usa en pruebas.

## 7. Configuración de SQLite

La base de datos vive en `/var/lib/escapeos/escapeos.db` (fuera de `/opt`, sobrevive a actualizaciones y reinicios). El usuario `escapeos` es el único que escribe:

```bash
sudo mkdir -p /var/lib/escapeos
sudo chown -R escapeos:escapeos /var/lib/escapeos
sudo chmod 750 /var/lib/escapeos
sudo -u escapeos env DATABASE_PATH=/var/lib/escapeos/escapeos.db \
  /opt/escape-os/venv/bin/python /opt/escape-os/scripts/init_db.py
ls -l /var/lib/escapeos
```

La aplicación activa SQLite en modo WAL con `busy_timeout` de 15 s, lo que permite lecturas concurrentes y evita bloqueos de escritura con 10 jugadores simultáneos.

## 8. Configuración de systemd

Instala la unidad del proyecto y actívala:

```bash
sudo cp /opt/escape-os/deploy/escape-os.service /etc/systemd/system/escape-os.service
sudo systemctl daemon-reload
sudo systemctl enable escape-os.service
sudo systemctl start escape-os.service
sudo systemctl status escape-os.service --no-pager
```

La unidad arranca Gunicorn con `/opt/escape-os/gunicorn.conf.py`:

- Escucha **solo en `127.0.0.1:8000`**.
- 2 procesos con 4 hilos cada uno (`gthread`): 8 peticiones concurrentes, suficiente para 10 jugadores.
- `Restart=always` y `RestartSec=3`: systemd reinicia la aplicación si falla.
- `User=escapeos`, `Group=escapeos`: no se ejecuta como root.
- `EnvironmentFile=/etc/escape-os/escapeos.env`: los secretos se leen del archivo protegido.

Comprueba que Gunicorn solo escucha en localhost:

```bash
ss -tlnp | grep 8000       # debe aparecer 127.0.0.1:8000
```

## 9. Configuración de Nginx

```bash
sudo cp /opt/escape-os/deploy/nginx-escape-os.conf /etc/nginx/sites-available/escape-os
sudo ln -sf /etc/nginx/sites-available/escape-os /etc/nginx/sites-enabled/escape-os
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t
sudo systemctl enable nginx
sudo systemctl reload nginx
```

Nginx recibe las conexiones por el puerto 80, sirve `/opt/escape-os/static/` y envía el resto a `127.0.0.1:8000` con la IP real del cliente en `X-Forwarded-For`.

## 10. Configuración del firewall UFW

Permite solo SSH y HTTP:

```bash
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow OpenSSH
sudo ufw allow 80/tcp
sudo ufw --force enable
sudo ufw status verbose
```

## 11. Inicio del servicio

Si no lo arrancaste en el paso 8:

```bash
sudo systemctl restart escape-os.service
sudo systemctl restart nginx
```

Comprobaciones:

```bash
systemctl is-active escape-os.service nginx
systemctl is-enabled escape-os.service nginx
ss -tlnp | grep -E '(:80 |:8000 )'
```

## 12. Comprobación del acceso mediante `http://IP`

Desde el propio servidor:

```bash
curl -I http://127.0.0.1/
curl -s http://127.0.0.1/api/ranking
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1/static/css/base.css
```

Desde otro equipo de la misma red (sustituye la IP):

- Juego: `http://192.168.1.50`
- Panel administrativo: `http://192.168.1.50/admin`

## 13. Reinicio del servidor

```bash
sudo reboot
```

Espera a que el servidor vuelva a arrancar. No inicies el servicio a mano.

## 14. Comprobación de que el juego sigue funcionando

Tras el reinicio:

```bash
systemctl is-active escape-os.service nginx
systemctl is-enabled escape-os.service nginx
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1/
curl -s http://127.0.0.1/api/ranking
ls -l /var/lib/escapeos/escapeos.db
```

Debe responder `active` y `200`, y el ranking debe conservar los jugadores y partidas anteriores (prueba de persistencia). Abre de nuevo `http://IP` desde otro dispositivo para confirmar.

## 15. Solución de errores frecuentes

| Síntoma | Comprobación | Solución |
|---|---|---|
| Nginx devuelve 502 | `systemctl status escape-os.service`, `journalctl -u escape-os.service -n 80` | Revisa `/etc/escape-os/escapeos.env`, permisos y que el servicio esté activo |
| El servicio no arranca | `journalctl -u escape-os.service -n 80` | Verifica `DATABASE_PATH` existente, permisos de `/var/lib/escapeos` y que `/opt/escape-os/venv/bin/gunicorn` exista |
| No carga el CSS | `sudo -u www-data ls /opt/escape-os/static/css` | Repite `chgrp -R www-data /opt/escape-os/static` y los permisos del paso 5 |
| No abre desde otro equipo | `sudo ufw status verbose`, `ip -br a` | Permite 80/tcp, usa la IP fija correcta y confirma que Nginx escucha en `0.0.0.0:80` |
| No se puede entrar al panel | Revisa `ADMIN_PASSWORD_HASH` y `journalctl` | Regenera el hash y reinicia: `sudo systemctl restart escape-os.service` |
| Aparece "contraseña administrativa no configurada" | `sudo cat /etc/escape-os/escapeos.env` | Define `ADMIN_PASSWORD_HASH` (o `ADMIN_PASSWORD`) y reinicia |
| Las sesiones se pierden al reiniciar | Revisa `SECRET_KEY` en el entorno | Define una `SECRET_KEY` fija en `/etc/escape-os/escapeos.env` |
| Error de permisos en SQLite | `ls -ld /var/lib/escapeos /var/lib/escapeos/escapeos.db` | `sudo chown -R escapeos:escapeos /var/lib/escapeos` |
| `nginx -t` falla | `sudo nginx -t` | Revisa la ruta `/opt/escape-os/static/` y la sintaxis de `nginx-escape-os.conf` |
| Cambió el código y no se ve | `sudo systemctl status escape-os.service` | Recopia el proyecto (paso 5) y `sudo systemctl restart escape-os.service` |
| El temporizador no es de 40 min | `grep GAME_DURATION /etc/escape-os/escapeos.env` | Ajusta `GAME_DURATION_MINUTES` y reinicia el servicio |
| El servidor no tiene la IP fija | `ip -br a`, `sudo netplan try` | Revisa el YAML de Netplan (paso 3) y la indentación |

---

## Operación habitual

```bash
# Ver registros en tiempo real
sudo journalctl -u escape-os.service -f

# Actualizar el código
sudo rsync -a --delete \
  --exclude '.venv' --exclude 'venv' --exclude '__pycache__' --exclude 'instance' \
  --exclude '.env' --exclude '*.zip' --exclude '.git' \
  --exclude '*.db' --exclude '*.db-wal' --exclude '*.db-shm' \
  ./ /opt/escape-os/
sudo chown -R root:escapeos /opt/escape-os
sudo chmod -R u=rwX,g=rX,o= /opt/escape-os
sudo chgrp -R www-data /opt/escape-os/static
sudo chmod o+x /opt/escape-os
sudo systemctl restart escape-os.service

# Copia de seguridad de la base de datos (con el servicio activo)
sudo sqlite3 /var/lib/escapeos/escapeos.db ".backup '/root/escapeos-$(date +%F).db'"
# Si no está instalado sqlite3:
sudo apt install -y sqlite3

# Exportar resultados CSV: panel /admin -> botón "Descargar CSV"
```

Para las capturas de evidencia (IP, systemd, UFW, Nginx, juego, panel, ranking y persistencia) consulta [`../EVIDENCIAS.md`](../EVIDENCIAS.md).
