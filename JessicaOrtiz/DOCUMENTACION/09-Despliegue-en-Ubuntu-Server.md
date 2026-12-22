# Despliegue en Ubuntu Server

La guía completa con los quince pasos y todos los comandos está en [`../ESCAPE-OS/deploy/DEPLOY_UBUNTU.md`](../ESCAPE-OS/deploy/DEPLOY_UBUNTU.md). Este documento resume la arquitectura del despliegue y el orden de trabajo.

> **Estado:** los archivos de despliegue están preparados y revisados, pero la instalación **no se ha ejecutado todavía en un Ubuntu Server real**. Las capturas pendientes y los comandos de evidencia están en [`../ESCAPE-OS/EVIDENCIAS.md`](../ESCAPE-OS/EVIDENCIAS.md).

## 1. Rutas del servidor

| Elemento | Ruta |
|---|---|
| Proyecto | `/opt/escape-os` |
| Entorno virtual | `/opt/escape-os/venv` |
| Configuración de Gunicorn | `/opt/escape-os/gunicorn.conf.py` |
| Base de datos SQLite | `/var/lib/escapeos/escapeos.db` |
| Archivo de entorno con secretos | `/etc/escape-os/escapeos.env` (permisos `600`) |
| Servicio systemd | `/etc/systemd/system/escape-os.service` |
| Sitio Nginx | `/etc/nginx/sites-available/escape-os` |
| Usuario del servicio | `escapeos` (sin privilegios) |

## 2. Resumen de pasos

1. Actualizar el sistema e instalar `python3`, `python3-venv`, `python3-pip`, `nginx`, `ufw`, `rsync`, `curl` y `openssh-server`.
2. Revisar interfaces y red con `ip -br a` e `ip route`.
3. Configurar la IP fija con Netplan (`deploy/netplan-example.yaml`).
4. Verificar dependencias del sistema.
5. Copiar el proyecto a `/opt/escape-os` con `rsync` y permisos seguros.
6. Crear el entorno virtual, instalar `requirements.txt`, generar `SECRET_KEY` y `ADMIN_PASSWORD_HASH`, y crear `/etc/escape-os/escapeos.env`.
7. Preparar `/var/lib/escapeos` e inicializar la base de datos con `scripts/init_db.py`.
8. Instalar y activar la unidad `escape-os.service`.
9. Configurar Nginx como proxy inverso en el puerto 80.
10. Configurar UFW para permitir solo SSH y HTTP.
11. Reiniciar los servicios y comprobar `is-active` e `is-enabled`.
12. Comprobar el acceso con `http://IP_DEL_SERVIDOR`.
13. Reiniciar Ubuntu Server.
14. Verificar que el servicio arranca solo y que el ranking conserva los datos.
15. Aplicar la tabla de solución de errores frecuentes si algo falla.

## 3. Comandos clave

### Instalación automática

```bash
cd ESCAPE-OS
sudo bash scripts/setup_ubuntu.sh
```

El script pide la contraseña del panel dos veces, genera la `SECRET_KEY` aleatoria y crea el archivo de entorno con permisos `600`. La IP fija se configura aparte con Netplan.

### Gunicorn

`gunicorn.conf.py` define:

- Escucha en `127.0.0.1:8000`.
- 2 workers con clase `gthread`.
- 4 hilos por worker.
- Timeout de 60 segundos.
- Registro en la salida estándar para que systemd lo capture en `journalctl`.

### systemd

```ini
[Service]
User=escapeos
Group=escapeos
WorkingDirectory=/opt/escape-os
EnvironmentFile=/etc/escape-os/escapeos.env
ExecStart=/opt/escape-os/venv/bin/gunicorn --config /opt/escape-os/gunicorn.conf.py wsgi:app
Restart=always
RestartSec=3
```

### Nginx

Nginx escucha en el puerto 80, sirve `/opt/escape-os/static/` y envía el resto a `127.0.0.1:8000`. Fija `X-Forwarded-For $remote_addr` para que la aplicación vea la IP real del cliente.

### UFW

```bash
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow OpenSSH
sudo ufw allow 80/tcp
sudo ufw --force enable
sudo ufw status verbose
```

## 4. Verificación después del despliegue

```bash
systemctl is-active escape-os.service nginx
systemctl is-enabled escape-os.service nginx
ss -tlnp | grep -E '(:80 |:8000 )'
curl -I http://127.0.0.1/
curl -s http://127.0.0.1/api/ranking
ls -l /var/lib/escapeos/escapeos.db
```

Después de reiniciar:

```bash
sudo reboot
# Tras el arranque:
systemctl is-active escape-os.service nginx
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1/
curl -s http://127.0.0.1/api/ranking
```

## 5. Evidencias pendientes

Las capturas que deben agregarse cuando se realice la instalación real son:

- IP fija con `ip -br a`.
- `systemctl status escape-os` activo y habilitado.
- `ufw status verbose` con SSH y HTTP.
- Configuración de Nginx y `nginx -t`.
- Juego abierto desde otro dispositivo con `http://IP`.
- Login y panel administrativo sin datos sensibles.
- Ranking público.
- Persistencia después de reiniciar.

Los comandos exactos y los espacios para las imágenes están en [`../ESCAPE-OS/EVIDENCIAS.md`](../ESCAPE-OS/EVIDENCIAS.md).

## 6. Copias de seguridad y mantenimiento

```bash
# Copia en línea de SQLite
sudo sqlite3 /var/lib/escapeos/escapeos.db ".backup '/root/escapeos-$(date +%F).db'"

# Registros
sudo journalctl -u escape-os.service -f
sudo tail -n 50 /var/log/nginx/escape-os-error.log

# Reiniciar tras cambiar el código o el entorno
sudo systemctl restart escape-os.service
```

Para actualizar el código, recópialo con `rsync` respetando las exclusiones de `.venv`, `instance`, `.env` y bases de datos, ajusta permisos y reinicia el servicio.

## 7. Qué falta probar en el servidor

- Arranque de Gunicorn con el archivo `gunicorn.conf.py`.
- Conexión de Nginx hacia Gunicorn y servicio de estáticos.
- Reglas de UFW y acceso desde otro equipo.
- Configuración de Netplan.
- Arranque automático tras `sudo reboot` y persistencia del ranking.
- Funcionamiento con diez jugadores concurrentes a través de Nginx.
