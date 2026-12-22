# Instalación y configuración

## 1. Requisitos

- Python 3.10 o posterior (probado con Python 3.14.2).
- En Windows: PowerShell, CMD o Git Bash. Gunicorn no se instala en Windows; se usa el servidor de desarrollo de Flask.
- En Ubuntu Server 22.04 LTS o posterior: `python3`, `python3-venv`, `python3-pip`, `nginx`, `ufw`, `rsync` y `curl`.
- Navegador moderno para usar el juego.

Las dependencias de Python están en `ESCAPE-OS/requirements.txt`:

```text
Flask>=3.0,<4.0
python-dotenv>=1.0,<2.0
gunicorn>=22.0,<24.0; sys_platform != "win32"
```

## 2. Instalación local

### Linux o macOS

```bash
cd ESCAPE-OS
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env
```

### Windows

```bat
cd ESCAPE-OS
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
copy .env.example .env
```

## 3. Variables de entorno

Copia `.env.example` como `.env` y ajusta los valores. El archivo `.env` no se sube al repositorio.

| Variable | Uso | Valor por defecto |
|---|---|---|
| `SECRET_KEY` | Clave para firmar sesiones. Obligatoria en producción. | Temporal aleatoria (solo desarrollo) |
| `ADMIN_PASSWORD_HASH` | Hash PBKDF2-SHA256 de la contraseña administrativa (recomendado). | — |
| `ADMIN_PASSWORD` | Contraseña administrativa en texto (alternativa si no hay hash). | — |
| `GAME_DURATION_MINUTES` | Duración de la partida en minutos (1–240). | `40` |
| `GAME_DURATION_SECONDS` | Duración en segundos; anula la anterior y sirve para pruebas (mínimo 5). | — |
| `DATABASE_PATH` | Ruta del archivo SQLite. | `instance/escapeos.db` |
| `APP_HOST` | Interfaz de escucha. | `127.0.0.1` |
| `APP_PORT` | Puerto de escucha. | `8000` |
| `APP_DEBUG` | `1` activa el modo depuración de Flask (solo desarrollo). | `0` |

Ejemplo mínimo para desarrollo:

```ini
SECRET_KEY=una_clave_aleatoria_larga
ADMIN_PASSWORD=MiPasswordAdmin
GAME_DURATION_MINUTES=40
```

## 4. Contraseña administrativa

Para generar el hash recomendado:

```bash
python scripts/generate_admin_hash.py
```

El script pide la contraseña y devuelve un hash. Pega el resultado en `ADMIN_PASSWORD_HASH` dentro de `.env`. Si no se define ninguna contraseña administrativa, el panel queda deshabilitado y la pantalla de login lo indica.

Puedes generar una clave de sesión con:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

## 5. Ejecución local

```bash
# Linux o macOS
.venv/bin/python app.py
# o
bash scripts/run_local.sh

# Windows
.venv\Scripts\python app.py
```

Con la configuración por defecto:

- Juego: <http://127.0.0.1:8000/>
- Panel administrativo: <http://127.0.0.1:8000/admin>

La base de datos se crea automáticamente en `instance/escapeos.db`. También se puede inicializar a mano con:

```bash
.venv/bin/python scripts/init_db.py
# Windows: .venv\Scripts\python.exe scripts\init_db.py
```

## 6. Instalación en Ubuntu Server

La instalación en servidor se hace con Gunicorn, systemd, Nginx y UFW. Hay dos opciones:

### Opción automática

```bash
cd ESCAPE-OS
sudo bash scripts/setup_ubuntu.sh
```

El script instala paquetes, crea el usuario `escapeos`, copia la aplicación a `/opt/escape-os`, crea el entorno virtual, prepara `/var/lib/escapeos`, genera `/etc/escape-os/escapeos.env` con permisos `600` (pide la contraseña del panel), inicializa la base de datos, instala systemd y Nginx, y activa UFW. La IP fija se configura aparte con Netplan.

### Opción manual

Sigue los quince pasos de [`../ESCAPE-OS/deploy/DEPLOY_UBUNTU.md`](../ESCAPE-OS/deploy/DEPLOY_UBUNTU.md) o el resumen de [09. Despliegue en Ubuntu Server](09-Despliegue-en-Ubuntu-Server.md).

## 7. Verificación rápida

```bash
curl -I http://127.0.0.1:8000/
curl -s http://127.0.0.1:8000/api/ranking
```

En Ubuntu, detrás de Nginx:

```bash
systemctl is-active escape-os.service nginx
systemctl is-enabled escape-os.service nginx
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1/
```

## 8. Solución de problemas locales

| Problema | Causa probable | Solución |
|---|---|---|
| El panel indica que no hay contraseña configurada | Faltan `ADMIN_PASSWORD_HASH` o `ADMIN_PASSWORD`. | Defínela en `.env` y reinicia la aplicación. |
| Las sesiones se pierden al reiniciar | No se definió `SECRET_KEY`. | Define una clave fija en `.env`. |
| `ModuleNotFoundError` | Dependencias no instaladas en el entorno virtual. | Activa `.venv` e instala `requirements.txt`. |
| El puerto 8000 está ocupado | Otra aplicación usa el puerto. | Cambia `APP_PORT` o detén el otro proceso. |
| No aparecen los estilos | El navegador tiene caché o falta la carpeta `static/`. | Recarga con caché limpia y verifica la estructura. |
