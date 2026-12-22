# Manual de administración

## 1. Acceso al panel

Abre `/admin` en el navegador:

- Local: `http://127.0.0.1:8000/admin`
- Ubuntu Server: `http://IP_DEL_SERVIDOR/admin`

Introduce la contraseña administrativa definida en el entorno. Si el servidor no tiene contraseña configurada, el login lo indica y no permite entrar.

La sesión administrativa caduca a las 2 horas. El botón **Cerrar sesión** elimina la sesión.

## 2. Configuración de la contraseña

La contraseña no se escribe en el código. Se configura en `.env` (desarrollo) o `/etc/escape-os/escapeos.env` (Ubuntu Server).

Recomendado:

```bash
python scripts/generate_admin_hash.py
```

Copia el hash en:

```ini
ADMIN_PASSWORD_HASH=pbkdf2:sha256:...
```

Alternativa en desarrollo:

```ini
ADMIN_PASSWORD=MiPasswordAdmin
```

Después de cambiar el archivo de entorno, reinicia el servicio:

```bash
sudo systemctl restart escape-os.service
```

En producción, el archivo debe pertenecer a `root:root` y tener permisos `600`.

## 3. Funciones del panel

### Estadísticas

Diez tarjetas resumen:

- Jugadores.
- Partidas totales.
- Partidas completadas.
- Partidas en curso.
- Partidas expiradas.
- Puntuación media.
- Mejor puntuación.
- Tiempo medio.
- Errores totales.
- Pistas totales.

### Tabla de partidas

Muestra cada partida con apodo, estado, puntuación, salas resueltas, errores, pistas, fechas, duración y acciones.

Permite:

- Buscar por apodo o por `#id`.
- Filtrar por estado (`Activa`, `Completada`, `Expirada`).
- Ordenar por puntuación, tiempo, fecha, salas, errores, pistas o apodo.
- Cambiar entre orden ascendente y descendente.
- Abrir **Detalle** para ver el estado, los puntos, los errores y la pista de cada una de las cinco salas.

### Descarga CSV

El botón **Descargar CSV** descarga un archivo con:

- Codificación UTF-8 con BOM.
- Separador `;`.
- Fin de línea CRLF.
- 33 columnas: datos de la partida y detalle de las cinco salas.

El archivo se llama `escape-os-resultados-AAAAMMDD-HHMMSS.csv` y se abre directamente en Excel o LibreOffice.

### Borrar partidas

1. Pulsa **Eliminar** en la fila de la partida.
2. Confirma en el cuadro de diálogo con **Eliminar definitivamente**.
3. La partida se borra junto con su progreso por sala.
4. Si el jugador no tiene más partidas, también se borra su registro y el apodo queda libre.

## 4. Seguridad del panel

- El login tiene un límite de cinco intentos fallidos por minuto e IP.
- Las operaciones de borrado y cierre de sesión exigen el token CSRF de la sesión.
- Las rutas administrativas verifican la sesión y devuelven 401 si no está autenticada.
- El panel usa cabeceras de seguridad y no muestra contraseñas ni tokens en la interfaz.
- Las capturas del panel no deben mostrar campos de contraseña ni datos sensibles.

## 5. Registros y diagnóstico

En Ubuntu Server:

```bash
sudo journalctl -u escape-os.service -f
sudo journalctl -u escape-os.service -n 100 --no-pager
tail -n 50 /var/log/nginx/escape-os-error.log
sudo systemctl status escape-os.service --no-pager
sudo nginx -t
```

Comprobaciones rápidas:

```bash
systemctl is-active escape-os.service nginx
systemctl is-enabled escape-os.service nginx
ss -tlnp | grep -E '(:80 |:8000 )'
curl -s http://127.0.0.1/api/ranking
```

## 6. Copias de seguridad

Con el servicio activo, usa la copia en línea de SQLite:

```bash
sudo sqlite3 /var/lib/escapeos/escapeos.db ".backup '/root/escapeos-$(date +%F).db'"
```

Para restaurar:

```bash
sudo systemctl stop escape-os.service
sudo cp /root/escapeos-AAAA-MM-DD.db /var/lib/escapeos/escapeos.db
sudo chown escapeos:escapeos /var/lib/escapeos/escapeos.db
sudo systemctl start escape-os.service
```

También se puede copiar el archivo con el servicio detenido. No copies solo el `.db` mientras hay escrituras activas si puedes usar `.backup`.

## 7. Actualización del código

```bash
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
```

## 8. Cambio de duración de la partida

Edita `/etc/escape-os/escapeos.env`:

```ini
GAME_DURATION_MINUTES=40
```

Reinicia el servicio. El cambio se aplica a las partidas nuevas; las partidas ya creadas conservan su fecha de caducidad.

## 9. Limpieza de datos de prueba

Las pruebas automáticas borran sus propias partidas desde el panel. Si quedan partidas de prueba, búscalas en el panel y elimínalas con confirmación. También puedes recrear una base limpia deteniendo el servicio y borrando `/var/lib/escapeos/escapeos.db`, pero esto elimina todos los datos.
