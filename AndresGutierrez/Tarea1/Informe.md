# Tarea 1 · Despliegue de un inventario en Ubuntu Server

| | |
| --- | --- |
| Estudiante y usuario administrador | Andrés Gutiérrez |
| Asignatura | Sistemas Operativos |
| Docente | Ing. Joaquín Pérez |
| Fecha | 10 de diciembre de 2026 |

## El sistema

El inventario permite consultar qué equipos hay en un laboratorio, dónde están y si están disponibles, en uso o en mantenimiento. El catálogo se puede leer sin iniciar sesión. El administrador puede registrar, editar y eliminar equipos desde el navegador. SQLite guarda los datos en dos tablas relacionadas, `equipos` y `categorias`, unidas por la clave foránea `categoria_id`.

- [Paquete de código y archivos de configuración](inventario.zip)
- [Código fuente de Flask](inventario/app.py)
- [Guía HTML del despliegue y juegos](Guia_Interactiva_Despliegue.html). Descárgala y ábrela en el navegador para ejecutar los juegos.

## Entorno y despliegue

| Componente | Configuración |
| --- | --- |
| VM | Ubuntu 26.04.1 LTS, `server-andres`, red en modo de adaptador puente |
| Instantánea previa | `Antes_Tarea1_Despliegue_2026-12-10` |
| Dirección de la VM | `http://192.168.20.54/` desde la red del laboratorio |
| Programa y entorno virtual | `/opt/inventario` y `/opt/inventario/venv` |
| Servicio | `inventario.service`, con Gunicorn escuchando en `127.0.0.1:8000` |
| Configuración privada | `/etc/inventario.env` con modo `640`, propietario `root:inventario` |
| SQLite y respaldo | `/var/lib/inventario/data.db` y `/var/backups/inventario` |

1. Tomé la instantánea y verifiqué el acceso SSH a la VM. Preparé Python, el entorno virtual, nginx, SQLite, UFW y cron con `apt`.
2. Creé el usuario de sistema `inventario` y las carpetas de código, datos y respaldo. Copié el proyecto a la VM e instalé las dependencias de `requirements.txt` en el entorno virtual.
3. Configuré `DATA_DIR`, `ADMIN_USER`, `ADMIN_PASSWORD` y `SECRET_KEY` en el archivo privado del servicio. Activé `inventario.service` con systemd y comprobé `/api/health` primero en el puerto interno de Gunicorn y después a través de nginx.
4. Apache ocupaba `:80` con su página predeterminada. Lo moví a `127.0.0.1:8081` y conservé esa página en `/apache-default.html` a través de nginx. Validé la configuración con `nginx -t` antes de iniciar el proxy. UFW quedó con entrada TCP para SSH (22) y HTTP (80).
5. Preparé un respaldo consistente con `sqlite3 .backup`, con verificación `PRAGMA quick_check`. Cron lo programa a las 02:30 de la VM, que usa UTC. El script conserva las copias durante el período definido por `-mtime +7`.

## Preguntas de la práctica

**¿Por qué el usuario tiene `nologin` y qué significa `700`?** `nologin` impide que la cuenta de servicio abra una sesión interactiva. El modo `700` permite únicamente al propietario leer, escribir y entrar a `/var/lib/inventario`. Así, el servicio puede gestionar SQLite desde su propia cuenta y el resto de usuarios sin privilegios carecen de acceso a los datos.

**¿Qué pasa con el PID de Gunicorn?** Al terminar el proceso principal con `SIGKILL`, systemd volvió a lanzar Gunicorn. El PID cambió de `48222` a `50112`. `Restart=always` exige el reinicio del servicio y `RestartSec=3` fija la espera entre intentos.

**¿Cómo se distinguen los puertos?** El navegador llega a nginx por `80/tcp`. Gunicorn escucha solo en la interfaz de loopback. Esa conexión interna transporta la petición de nginx hacia Flask y se puede revisar con `ss -ltnp`.

## Verificación

- [Servicio de Gunicorn activo](evidencias/01_servicio.png)
- [UFW activo con 22/tcp y 80/tcp](evidencias/02_firewall.png)
- [Permisos y dueño de las carpetas](evidencias/03_permisos.png)
- [Respaldos de SQLite y horario de cron](evidencias/04_respaldo.png)
- [Inventario en el navegador con el administrador](evidencias/05_inventario_administrador.jpg)
- [Verificación del servicio y de los datos tras reiniciar](evidencias/06_reinicio.png)

Las imágenes de consola reproducen la salida de los comandos reales ejecutados en la VM o desde Windows, según la prueba. Antes del reinicio comprobé el inicio de sesión, el filtro por estado y la creación, lectura, edición y eliminación de un registro temporal desde el navegador. Tras el reinicio, el ID de arranque cambió, los tres equipos de demostración conservaron sus IDs y `/api/health` respondió también desde Windows. nginx arrancó al terminar la espera de red de Ubuntu, que añadió unos dos minutos al inicio del acceso web.

## Retos y recuperación

| Prueba | Resultado observado | Recuperación |
| --- | --- | --- |
| Detener `inventario` | nginx respondió `502`. | Arranqué `inventario` y `/api/health` volvió a responder `{"ok":true}`. |
| Dejar `/var/lib/inventario` con modo `000` | La ruta de salud respondió `503`. El diario registró `sqlite3.OperationalError: unable to open database file`. | Restauré el modo `700` y repetí la comprobación. |
| Omitir un punto y coma en una configuración temporal de nginx | `nginx -t` devolvió `unexpected "}"` e identificó la línea. | Continué con la configuración activa y confirmé que pasaba `nginx -t`. |
| Quitar `80/tcp` de UFW | `curl` desde Windows agotó el tiempo de espera. | Restauré `80/tcp`, comprobé las reglas y repetí la petición con éxito. |

[Salida de las cuatro pruebas y recuperación](evidencias/07_retos.png).

## Conclusión

El despliegue separa la aplicación web, sus datos y el servicio que recibe las conexiones. Gunicorn ejecuta Flask, nginx recibe las solicitudes y systemd mantiene el proceso activo. SQLite almacena el inventario en un directorio persistente que se puede respaldar sin detener la aplicación.
