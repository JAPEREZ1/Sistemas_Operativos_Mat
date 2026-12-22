# Evidencias de despliegue de ESCAPE OS

Documento para agregar las capturas reales de las pruebas en Ubuntu Server.
**Espacios pendientes:** sustituye cada línea `_[Captura pendiente: ...]_` por la imagen correspondiente.
Guarda las capturas en una carpeta llamada `evidencias/` junto a este archivo y enlázalas así:

```markdown
![Descripción](evidencias/01-ip-servidor.png)
```

Sustituye `192.168.1.50` por la IP real de tu servidor y `ens33` por tu interfaz.

---

## 1. IP del servidor mediante `ip -br a`

Comando exacto en Ubuntu Server:

```bash
ip -br a
```

Debe verse la interfaz con la IP fija (por ejemplo `ens33  UP  192.168.1.50/24`).

_[Captura pendiente: salida de `ip -br a` con la IP fija del servidor]_

---

## 2. Estado del servicio mediante `systemctl status escape-os`

Comando exacto:

```bash
systemctl status escape-os --no-pager
```

Debe verse `Loaded: loaded`, `Active: active (running)`, `Enabled: enabled` y el proceso Gunicorn con el usuario `escapeos`.

_[Captura pendiente: salida de `systemctl status escape-os` en estado active (running)]_

---

## 3. Estado del firewall mediante `ufw status`

Comando exacto:

```bash
sudo ufw status verbose
```

Debe verse `Status: active`, `Default: deny (incoming)`, `allow (outgoing)` y las reglas para `OpenSSH` (22) y `80/tcp`.

_[Captura pendiente: salida de `sudo ufw status verbose` con SSH y HTTP permitidos]_

---

## 4. Configuración de Nginx

Comandos exactos:

```bash
sudo cat /etc/nginx/sites-available/escape-os
```

También se recomienda mostrar la prueba de configuración y el puerto de escucha:

```bash
sudo nginx -t
ss -tlnp | grep -E '(:80 |:8000 )'
```

Debe verse Nginx escuchando en el puerto 80 y Gunicorn solo en `127.0.0.1:8000`.

_[Captura pendiente: archivo de configuración de Nginx y/o salida de `nginx -t`]_

_[Captura pendiente: salida de `ss -tlnp` mostrando Nginx en :80 y Gunicorn en 127.0.0.1:8000]_

---

## 5. Juego abierto desde otro dispositivo mediante `http://IP`

Desde otro equipo o dispositivo conectado a la misma red (no desde el propio servidor), abre en el navegador:

```text
http://192.168.1.50
```

Comprueba la portada con el ranking y el campo de apodo. Desde una terminal de otro equipo también puedes validar con:

```bash
curl -I http://192.168.1.50/
```

Debe devolver `HTTP/1.1 200 OK`.

_[Captura pendiente: navegador de otro dispositivo mostrando el juego en http://IP]_

---

## 6. Panel administrativo

Abre en el navegador:

```text
http://192.168.1.50/admin
```

Introduce la contraseña administrativa configurada en el despliegue. Debe verse el panel con estadísticas y partidas.

_[Captura pendiente: pantalla de login del panel administrativo]_

_[Captura pendiente: panel administrativo abierto con estadísticas y tabla de partidas]_

---

## 7. Ranking de jugadores

Con al menos dos partidas completadas, abre:

```text
http://192.168.1.50
```

La sección de ranking público muestra el top de jugadores ordenado por puntuación. También puedes consultar la API:

```bash
curl -s http://192.168.1.50/api/ranking
```

_[Captura pendiente: ranking público en la portada con jugadores y puntuaciones]_

---

## 8. Prueba de persistencia después de reiniciar Ubuntu

Antes del reinicio, anota las partidas o el ranking existente. Reinicia:

```bash
sudo reboot
```

Tras el arranque, sin iniciar el servicio a mano, ejecuta:

```bash
systemctl is-active escape-os nginx
systemctl is-enabled escape-os nginx
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1/
curl -s http://127.0.0.1/api/ranking
ls -l /var/lib/escapeos/escapeos.db
```

Debe verse:

- `active` y `enabled` en ambos servicios.
- Código HTTP `200`.
- El ranking conserva los jugadores y partidas anteriores.
- El archivo `/var/lib/escapeos/escapeos.db` existe.

_[Captura pendiente: salida de systemctl y curl tras el reinicio mostrando el servicio activo]_

_[Captura pendiente: juego y ranking abiertos tras el reinicio conservando los datos]_

---

## Comprobación adicional: reinicio automático si la aplicación falla

```bash
sudo systemctl kill -s SIGKILL escape-os
sleep 5
systemctl is-active escape-os
```

Debe volver a mostrar `active` gracias a `Restart=always`.

_[Captura pendiente (opcional): systemctl mostrando que el servicio vuelve a estar active tras el fallo]_
