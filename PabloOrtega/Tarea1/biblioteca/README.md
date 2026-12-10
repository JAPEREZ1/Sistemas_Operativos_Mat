# Estante · Biblioteca con Flask y SQLite

Estante permite consultar y organizar una biblioteca. Relaciona los libros con sus categorías y ofrece un catálogo público con búsqueda y filtros. El administrador puede crear, editar y eliminar libros, además de gestionar categorías. Los registros se guardan en una base SQLite persistente; el usuario y la contraseña de administración se leen del entorno.

Los seis registros que añade `seed-demo` son **datos ficticios de demostración**. No se insertan libros automáticamente cada vez que arranca la aplicación.

## Ejecución local en Windows

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Completa `.env` con `ADMIN_USER`, `ADMIN_PASSWORD` y `SECRET_KEY`. La contraseña debe tener al menos 12 caracteres. Para generar una clave aleatoria de sesión:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

No publiques el archivo `.env`. Después:

```powershell
.\.venv\Scripts\python.exe -m flask --app app seed-demo
.\.venv\Scripts\python.exe app.py
```

Abre http://localhost:5000. La ruta `/api/health` responde `{"ok": true}`. El servidor de desarrollo se detiene con Ctrl+C.

## Variables

| Variable | Uso |
|---|---|
| `DATA_DIR` | Directorio que contiene `data.db`; en Ubuntu: `/var/lib/biblioteca` |
| `ADMIN_USER` | Nombre completo del administrador |
| `ADMIN_PASSWORD` | Contraseña de acceso, proporcionada de forma privada |
| `SECRET_KEY` | Clave aleatoria estable para firmar las sesiones |
| `PORT` | Puerto del servidor de desarrollo; por defecto, 5000 |

No se almacena la contraseña en el código ni en la base de datos. Se utiliza su hash en memoria para verificar los intentos de inicio de sesión. Las operaciones de escritura requieren autenticación y un token CSRF.

## Despliegue en Ubuntu

Los archivos de `deploy/` configuran el servicio `biblioteca`, el proxy Nginx y las copias de seguridad. El proceso detallado y las evidencias están en el informe que acompaña este proyecto.

1. Instala `python3 python3-venv nginx sqlite3 ufw curl unzip cron`.
2. Crea el usuario de sistema `biblioteca`, con shell `/usr/sbin/nologin`.
3. Coloca el código en `/opt/biblioteca` y crea el entorno virtual en `/opt/biblioteca/venv`.
4. Guarda las variables privadas en `/etc/biblioteca.env`, con propietario `root:biblioteca` y permisos `640`.
5. Crea `/var/lib/biblioteca` y `/var/backups/biblioteca`, con propietario `biblioteca:biblioteca`. El directorio de datos debe tener permisos `700`.
6. Instala `deploy/biblioteca.service` en `/etc/systemd/system/`.
7. Instala el sitio de Nginx y habilita su enlace en `sites-enabled`. Valida con `nginx -t` antes de recargar.
8. Permite los puertos TCP 22 y 80 antes de activar UFW.
9. Instala el script de respaldo en `/usr/local/bin/biblioteca-backup` y el archivo cron en `/etc/cron.d/biblioteca-backup`.
10. Verifica que la aplicación y sus datos sigan disponibles después de reiniciar Ubuntu.

El código queda bajo `root:biblioteca`, con permisos de lectura y ejecución para el grupo. Solo el directorio de datos es escribible por el servicio; el proceso web se ejecuta sin privilegios de root. Gunicorn escucha en `127.0.0.1:8000` y Nginx recibe las conexiones del navegador en el puerto 80.

## Comandos de administración

```bash
sudo systemctl enable --now biblioteca nginx
systemctl status biblioteca --no-pager
curl http://127.0.0.1:8000/api/health
sudo ufw status verbose
sudo -u biblioteca /usr/local/bin/biblioteca-backup
sudo ls -lh /var/backups/biblioteca
sudo journalctl -u biblioteca -n 20 --no-pager
```

El respaldo utiliza la función `.backup` de SQLite y verifica su integridad. Conserva las copias de los últimos siete días. La tarea cron queda programada a las 02:30 de la zona horaria del servidor.
