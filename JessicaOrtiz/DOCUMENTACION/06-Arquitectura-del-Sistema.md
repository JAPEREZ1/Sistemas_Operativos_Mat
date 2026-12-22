# Arquitectura del sistema

## 1. Visión general

ESCAPE OS sigue una arquitectura cliente-servidor en tres capas:

1. **Cliente (navegador):** HTML5, CSS3 y JavaScript sin dependencias externas. Construye la interfaz, ejecuta el temporizador y consume la API JSON.
2. **Servidor de aplicaciones:** Flask con Gunicorn en producción. Expone páginas y API. Toda la lógica y la validación viven en Python.
3. **Persistencia:** SQLite con tres tablas y modo WAL.

En Ubuntu Server, Nginx recibe el tráfico del puerto 80, sirve los archivos estáticos y actúa como proxy inverso hacia Gunicorn en `127.0.0.1:8000`. systemd gestiona el servicio con el usuario `escapeos`. UFW permite solo SSH y HTTP.

![Diagrama de arquitectura](../IMAGENES/arquitectura.png)

## 2. Componentes del proyecto

| Componente | Archivo o carpeta | Responsabilidad |
|---|---|---|
| Aplicación Flask | `app.py` | Rutas de páginas, API del juego, API administrativa, cabeceras de seguridad, manejo de errores y `ProxyFix`. |
| Punto de entrada | `wsgi.py` | Expone `app` para Gunicorn (`wsgi:app`). |
| Configuración | `config.py` | Lee variables de entorno y `.env`; define duración, rutas, sesión y límites. |
| Base de datos | `database.py` | Conexión SQLite, PRAGMAs (WAL, `busy_timeout`, claves foráneas) y esquema. |
| Acceso a datos | `models.py` | Consultas SQL parametrizadas para jugadores, partidas, progreso y ranking. |
| Salas | `services/rooms.py` | Definición de las cinco salas, normalización y validadores. |
| Juego | `services/game_service.py` | Apodo único, estado, respuestas, pistas, expiración, reinicio, ranking y puntuación. |
| Administración | `services/admin_service.py` | Estadísticas, detalle por sala, borrado y exportación CSV. |
| Seguridad | `services/security.py` | Login administrativo, hash PBKDF2, CSRF, límite de intentos y decorador `admin_required`. |
| Errores | `services/errors.py` | Error de negocio con código HTTP y código interno. |
| Plantillas | `templates/` | `index.html`, `game.html`, `victory.html`, `admin.html`. |
| Estáticos | `static/` | CSS, JavaScript, logo y favicon propios. |
| Despliegue | `deploy/` y `scripts/` | Unidad systemd, sitio Nginx, plantilla de entorno, Netplan y scripts de instalación. |
| Pruebas | `tests/` | Unitarias, humo HTTP, concurrencia y navegador real. |
| Configuración Gunicorn | `gunicorn.conf.py` | Escucha en `127.0.0.1:8000`, 2 workers `gthread` con 4 hilos, timeout 60 s. |

## 3. Flujo de una petición

### Inicio de partida

1. El navegador envía `POST /api/players/start` con el apodo.
2. Flask valida el formato, comprueba la unicidad sin distinguir mayúsculas y aplica el límite de partidas por IP.
3. El servicio crea un jugador con token aleatorio y una partida con `started_at` y `expires_at`.
4. La sesión de Flask guarda `player_token` y `game_id`.
5. La respuesta contiene el estado público: salas, sala actual sin secretos, tiempo restante y puntuación.

### Carga de la partida

1. El cliente pide `GET /api/game/state`.
2. El servidor busca la partida de la sesión, calcula la expiración, construye el estado de las salas y envía solo la sala actual pública.
3. Si la partida expiró, la marca como `expired` y bloquea respuestas y pistas.

### Respuesta a una sala

1. El cliente envía `POST /api/game/answer` con `room_id` y `answer`.
2. El servidor comprueba que la partida esté activa, que la sala sea la actual y que la respuesta sea válida.
3. Si es incorrecta, suma un error en la partida y en la sala.
4. Si es correcta, calcula los puntos (base − pista), actualiza el progreso, avanza `current_room` y recalcula la puntuación total.
5. Al resolver la quinta sala, marca la partida como `completed` y registra `finished_at` y `duration_seconds`.

### Pista

`POST /api/game/hint` marca la pista de la sala actual como usada (solo una vez) y devuelve el texto. La penalización se descuenta al resolver la sala.

### Panel administrativo

El login crea una sesión administrativa separada y devuelve un token CSRF. Las operaciones de escritura exigen `X-CSRF-Token`. El resumen se sirve en `GET /api/admin/overview`. El CSV se genera en el servidor con BOM UTF-8, separador `;`, fin de línea CRLF y 33 columnas.

## 4. Modelo de datos

```text
players (1) ───< games (1) ───< room_progress
```

- **players:** `id`, `nickname`, `nickname_key` (único), `token` (único), `created_at`.
- **games:** `id`, `player_id`, `status`, `current_room`, `score`, `hints_used`, `errors`, `started_at`, `expires_at`, `finished_at`, `duration_seconds`, `last_seen_at`.
- **room_progress:** `id`, `game_id`, `room_id`, `hint_used`, `errors`, `solved`, `points_awarded`, `solved_at`, con unicidad por `(game_id, room_id)`.

Las fechas se guardan en UTC con formato ISO 8601. Las claves foráneas tienen `ON DELETE CASCADE`. Al borrar la última partida de un jugador, se borra el jugador y se libera el apodo.

### Concurrencia

Cada conexión activa:

```sql
PRAGMA foreign_keys = ON;
PRAGMA busy_timeout = 15000;
PRAGMA journal_mode = WAL;
PRAGMA synchronous = NORMAL;
```

WAL permite lecturas concurrentes mientras hay una escritura. Gunicorn usa 2 procesos con 4 hilos (`gthread`), lo que da 8 peticiones simultáneas. Se probó con 10 clientes paralelos sobre el servidor de desarrollo en Windows; en Ubuntu el punto de atención es la configuración de workers y permisos de `/var/lib/escapeos`.

## 5. API

| Método y ruta | Descripción |
|---|---|
| `GET /`, `/jugar`, `/victoria`, `/admin` | Páginas HTML. |
| `POST /api/players/start` | Crea jugador y partida. |
| `GET /api/game/state` | Estado de la partida de la sesión. |
| `GET /api/game/summary` | Resumen ligero para la portada. |
| `POST /api/game/answer` | Envía una respuesta. |
| `POST /api/game/hint` | Solicita la pista de la sala actual. |
| `POST /api/game/restart` | Reinicia tras completar o expirar. |
| `GET /api/ranking` | Top 10 público. |
| `POST /api/admin/login` | Inicia sesión administrativa. |
| `POST /api/admin/logout` | Cierra sesión (requiere CSRF). |
| `GET /api/admin/session` | Estado de la sesión administrativa. |
| `GET /api/admin/overview` | Estadísticas y partidas con detalle. |
| `DELETE /api/admin/games/<id>` | Borra una partida (requiere CSRF). |
| `GET /api/admin/export.csv` | Descarga CSV de resultados. |

## 6. Seguridad

- **Validación en servidor:** respuestas, pistas y validadores no se envían al cliente antes de tiempo.
- **Credenciales fuera del código:** `SECRET_KEY` y `ADMIN_PASSWORD_HASH` se leen de variables de entorno.
- **Hash PBKDF2-SHA256:** la contraseña administrativa no se guarda en claro.
- **CSRF:** borrado y cierre de sesión exigen token en cabecera.
- **Sesiones:** cookies `HttpOnly` y `SameSite=Lax`, con 12 horas de duración de jugador y 2 horas de administración.
- **Límites:** 5 intentos de login administrativo por minuto e IP y 30 inicios de partida por minuto e IP.
- **SQL:** consultas parametrizadas; interpolación dinámica solo con lista blanca de columnas.
- **Cabeceras:** CSP estricta (`default-src 'self'`, sin scripts externos), `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy` y `no-store` en HTML, JSON y CSV.
- **Proxy:** Nginx fija `X-Forwarded-For $remote_addr`; Flask confía en un proxy con `ProxyFix(x_for=1, x_proto=1)` para evitar que un cliente falsifique su IP.
- **Frontend:** se usa `textContent` y `createElement` para evitar XSS.

## 7. Despliegue

| Elemento | Ruta o valor |
|---|---|
| Aplicación | `/opt/escape-os` |
| Entorno virtual | `/opt/escape-os/venv` |
| Base de datos | `/var/lib/escapeos/escapeos.db` |
| Entorno con secretos | `/etc/escape-os/escapeos.env` (permisos `600`) |
| Servicio systemd | `/etc/systemd/system/escape-os.service` |
| Sitio Nginx | `/etc/nginx/sites-available/escape-os` |
| Gunicorn | `127.0.0.1:8000`, 2 workers `gthread` × 4 hilos |
| Nginx | `0.0.0.0:80` |
| Usuario del servicio | `escapeos` (sin privilegios) |

El script `scripts/setup_ubuntu.sh` automatiza la mayor parte. La guía manual paso a paso está en [`../ESCAPE-OS/deploy/DEPLOY_UBUNTU.md`](../ESCAPE-OS/deploy/DEPLOY_UBUNTU.md).

## 8. Decisiones de diseño

- **SQLite en lugar de un servidor de base de datos:** suficiente para el aula y fácil de incluir en el ZIP. Con WAL y `busy_timeout` soporta la concurrencia pedida.
- **Gunicorn con hilos (`gthread`):** reduce el bloqueo de peticiones ligeras de SQLite con pocos procesos.
- **Ranking por mejor partida por jugador:** evita que un mismo apodo ocupe varias posiciones.
- **Panel sin acceso desde el juego:** separa la experiencia del jugador de la administración y evita rutas de escritura en el flujo normal.
- **Sin registros con contraseña:** reduce datos personales y complejidad; el apodo único identifica la partida.
