# ESCAPE OS: El desafío del sistema

Escape room web de temática tecnológica (ciberseguridad, sistemas operativos y Linux) desarrollado con **Python + Flask**, **SQLite**, **HTML5/CSS3/JavaScript**, **Nginx**, **Gunicorn** y **systemd**, preparado para ejecutarse en **Ubuntu Server 22.04 LTS o posterior**.

El jugador introduce un apodo único (sin registro) y dispone de **40 minutos configurables** para superar **5 salas** de forma progresiva. Las respuestas se validan **siempre en el servidor**. Al completar las cinco salas se muestra una pantalla de victoria con la puntuación final. Un panel administrativo protegido por contraseña permite consultar jugadores, avances, errores, pistas, puntuaciones y tiempos, ordenar el ranking, descargar un CSV y borrar partidas.

---

## Documentación e imágenes

- [Documentación del proyecto](../DOCUMENTACION/README.md): informe técnico, instalación, manuales, salas, arquitectura, requisitos, pruebas y despliegue en Ubuntu Server.
- [Galería de imágenes](../IMAGENES/README.md): capturas reales de la aplicación y diagrama de arquitectura.
- [Evidencias de despliegue](EVIDENCIAS.md): comandos y espacios para las capturas de Ubuntu Server (pendientes de realizar en el servidor real).

---

## 1. Características

### Juego
- Pantalla de inicio tipo videojuego: fondo oscuro con azul eléctrico, morado y negro, orbes animados, rejilla en movimiento, terminal animada, tipografía moderna y diseño adaptable a ordenador, tableta y móvil.
- Apodo único por jugador (sin registro). Se admiten letras, números, espacios, punto, guion y guion bajo (3 a 16 caracteres).
- Partida individual con temporizador de **40 minutos** configurable (`GAME_DURATION_MINUTES` o `GAME_DURATION_SECONDS`).
- **5 salas** desbloqueadas en orden:
  1. **El proceso perdido** (procesos de Linux, 100 pts) — identifica el proceso intruso por su PID y termínalo con la señal que no puede ignorar. Consola rápida con fichas de comando.
  2. **La memoria oculta** (administración de memoria, 120 pts) — traduce la dirección lógica 1300 a dirección física con páginas de 256 bytes y una tabla de páginas.
  3. **El bloqueo del sistema** (interbloqueos, 140 pts) — entrega una secuencia segura completa aplicando el algoritmo del banquero. Se acepta **cualquier secuencia segura válida** (se comprueba en el servidor simulando el algoritmo). Fichas de secuencia.
  4. **Los permisos secretos** (permisos de archivos Linux, 110 pts) — configura `-rwxr-x---` con un panel interactivo de permisos y escribe su equivalente octal.
  5. **El núcleo del sistema** (servicios de Linux, 130 pts) — escribe el comando de `systemctl` que inicia y habilita `escape-gate` ahora y en el arranque. Fichas de comando.
- Cada sala tiene: historia breve, pista visual, actividad interactiva, campo de respuesta, botón **Comprobar**, pista opcional que resta puntos, mensajes de acierto/error y puntos por resolver.
- Puntuación máxima **600 puntos**. Cada pista resta su penalización al resolver la sala (25, 30, 35, 30 y 35 pts respectivamente). Los errores no restan puntos, pero quedan registrados.
- Temporizador visible que cambia de color en los últimos 5 minutos y en el último minuto. Al agotarse el tiempo la partida queda bloqueada y se ofrece **Reintentar misión**.
- Barra de progreso de las 5 salas, mapa lateral, registro de actividad, indicadores de pistas y errores.
- Persistencia del progreso al recargar la página (sesión + base de datos) y sincronización periódica con el servidor.
- Pantalla final de victoria con puntuación, posición en el ranking, tiempo, pistas, errores, desglose por sala y confeti.
- Ranking público (top 10) en la portada: mejor partida completada de cada jugador, ordenada por puntuación y, en caso de empate, por menor tiempo.

### Panel administrativo (`/admin`)
- Acceso independiente protegido por contraseña (hash almacenado en variable de entorno).
- Estadísticas generales: jugadores, partidas totales, completadas, en curso, expiradas, puntuación media, mejor puntuación, tiempo medio, errores y pistas totales.
- Tabla de partidas y jugadores con búsqueda por apodo o `#id`, filtro por estado y orden por puntuación, tiempo, fecha, salas, errores, pistas o apodo (ascendente/descendente).
- Detalle desplegable por partida: estado, puntos, errores y pista usada en cada una de las 5 salas, fechas de inicio, caducidad y fin, y duración.
- Descarga de resultados en **CSV** (UTF-8 con BOM, separador `;`, 33 columnas: datos de la partida y detalle de cada sala).
- Borrado de partidas con confirmación (libera el apodo si el jugador ya no tiene más partidas).
- Cierre de sesión.

### Seguridad
- Validación de todas las respuestas **en el servidor** (`services/rooms.py`). El frontend nunca recibe respuestas correctas, validadores ni pistas no reveladas.
- `SECRET_KEY` y contraseña administrativa leídas de **variables de entorno**; ninguna credencial está escrita en el código.
- Contraseña administrativa almacenada como **hash PBKDF2-SHA256** (`ADMIN_PASSWORD_HASH`); también se admite `ADMIN_PASSWORD` en el entorno (comparación en tiempo constante) como alternativa.
- Rutas administrativas protegidas con sesión (`@admin_required`); las operaciones de escritura (borrado, cierre de sesión) exigen **token CSRF** en la cabecera `X-CSRF-Token`.
- Límite de intentos de login administrativo (5 por minuto e IP) y de creación de partidas.
- Consultas SQL **parametrizadas** en toda la capa de datos (`models.py`); la única interpolación dinámica usa una lista blanca de columnas.
- Cookies de sesión `HttpOnly` y `SameSite=Lax`, caducidad de 12 horas y sesión administrativa de 2 horas.
- Cabeceras de seguridad: `Content-Security-Policy`, `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy` y `Cache-Control: no-store` en páginas y API.
- El HTML del cliente se construye con `textContent`/`createElement` (sin `innerHTML` con datos del usuario).
- Archivo de entorno de producción con permisos `600` y propietario `root`.

### Preparación para Ubuntu Server
- Aplicación escuchando **solo en `127.0.0.1:8000`** con Gunicorn; Nginx publica el **puerto 80**.
- Base de datos SQLite persistente en `/var/lib/escapeos/escapeos.db`.
- Servicio `systemd` con usuario sin privilegios `escapeos`, arranque automático y reinicio automático si falla.
- Firewall UFW activo permitiendo solo SSH y HTTP (80/tcp).
- Script de instalación automática y guía paso a paso.

---

## 2. Tecnologías utilizadas

| Capa | Tecnología |
|---|---|
| Backend | Python 3 (probado con 3.14; compatible con 3.10+ de Ubuntu 22.04), Flask 3.1 |
| Base de datos | SQLite 3 (módulo `sqlite3` de la biblioteca estándar, modo WAL) |
| Servidor de aplicaciones | Gunicorn (2 workers) |
| Servidor web | Nginx (proxy inverso y archivos estáticos) |
| Administración de servicios | systemd |
| Frontend | HTML5, CSS3 (variables, grid, animaciones, `prefers-reduced-motion`), JavaScript ES6+ sin dependencias externas |
| Seguridad | Werkzeug (hash de contraseñas), `secrets`, `hmac`, CSRF por token |
| Entorno | python-dotenv |
| Pruebas | `unittest`, cliente HTTP propio (smoke test) y Chrome sin cabeza vía CDP (Node.js 22, sin paquetes npm) |

No se usan frameworks CSS ni librerías JavaScript externas: todo el diseño y la interactividad son propios y funcionan sin conexión a Internet.

---

## 3. Estructura de carpetas

```
escape-os/
├── app.py                      # Aplicación Flask: páginas, API del juego y API de administración
├── wsgi.py                     # Punto de entrada para Gunicorn (wsgi:app)
├── gunicorn.conf.py            # Configuración de Gunicorn (127.0.0.1:8000, 2 procesos x 4 hilos)
├── config.py                   # Configuración desde variables de entorno
├── database.py                 # Conexión SQLite y esquema de tablas
├── models.py                   # Acceso a datos (consultas parametrizadas)
├── requirements.txt            # Dependencias Python
├── .env.example                # Plantilla de variables de entorno para desarrollo local
├── .gitignore
├── README.md                   # Este documento
├── EVIDENCIAS.md               # Plantilla para capturas de evidencia del despliegue
├── services/
│   ├── __init__.py
│   ├── rooms.py                # Definición de las 5 salas y validadores de respuestas
│   ├── game_service.py         # Lógica de partida: apodo, estado, respuestas, pistas, reinicio
│   ├── admin_service.py        # Estadísticas, listado, borrado y exportación CSV
│   ├── security.py             # Login admin, CSRF, límite de intentos, decorador admin_required
│   └── errors.py               # Error de negocio con código HTTP
├── templates/
│   ├── index.html              # Pantalla de inicio + ranking público
│   ├── game.html               # Sala de juego (HUD, progreso, sala actual, mapa, registro)
│   ├── victory.html            # Pantalla final de victoria
│   └── admin.html              # Login y panel administrativo
├── static/
│   ├── css/
│   │   ├── base.css            # Sistema de diseño compartido
│   │   ├── index.css           # Portada
│   │   ├── game.css            # Juego
│   │   ├── victory.css         # Victoria
│   │   └── admin.css           # Panel administrativo
│   ├── js/
│   │   ├── common.js           # Utilidades (fetch con errores, DOM seguro, formatos de tiempo)
│   │   ├── index.js            # Apodo, continuar partida, ranking, terminal animada
│   │   ├── game.js             # Temporizador, render de salas, widgets, modales, sincronización
│   │   ├── victory.js          # Resultados y confeti
│   │   └── admin.js            # Login, estadísticas, tabla, detalle, borrado, CSV
│   └── img/
│       ├── logo.svg
│       └── favicon.svg
├── scripts/
│   ├── setup_ubuntu.sh         # Instalación automática completa en Ubuntu Server
│   ├── run_local.sh            # Ejecución local en Linux/macOS
│   ├── init_db.py              # Crea las tablas de la base de datos
│   ├── generate_admin_hash.py  # Genera el hash de la contraseña administrativa
│   └── build_zip.py            # Empaqueta el proyecto en un ZIP (excluye .venv, instance, .env y bases de datos)
├── deploy/
│   ├── DEPLOY_UBUNTU.md        # Comandos de despliegue paso a paso
│   ├── escape-os.service       # Unidad systemd
│   ├── nginx-escape-os.conf    # Sitio Nginx (puerto 80 -> 127.0.0.1:8000)
│   ├── escapeos.env.example    # Plantilla del archivo de entorno de producción
│   └── netplan-example.yaml    # Ejemplo de IP fija (Netplan)
└── tests/
    ├── test_validators.py      # Pruebas unitarias de los validadores
    ├── smoke_test.py           # Pruebas HTTP reales contra el servidor en ejecución
    ├── concurrency_test.py     # Prueba HTTP con 10 jugadores simultáneos
    └── browser_test.mjs        # Prueba de interfaz real con Chrome sin cabeza (CDP)
```

En tiempo de ejecución se crean (no se versionan): `instance/` (base de datos local) y `__pycache__/`.

---

## 4. Instalación local

Requisitos: Python 3.10 o posterior. En Windows, Gunicorn no se instala (solo es necesario en Linux); se usa el servidor de desarrollo de Flask.

### Linux / macOS

```bash
cd escape-os
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env
```

### Windows (PowerShell o CMD)

```bat
cd escape-os
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
copy .env.example .env
```

Edita `.env` (o define variables de entorno) con al menos:

```ini
SECRET_KEY=una_clave_aleatoria_larga
ADMIN_PASSWORD=MiPasswordAdmin   # o mejor: ADMIN_PASSWORD_HASH=...
GAME_DURATION_MINUTES=40
```

Para generar el hash de la contraseña administrativa (recomendado):

```bash
python scripts/generate_admin_hash.py
# Pega el resultado en ADMIN_PASSWORD_HASH dentro de .env
```

Si no se define `SECRET_KEY`, la aplicación genera una clave temporal y avisa en el log (las sesiones se pierden al reiniciar). Si no se define ninguna contraseña administrativa, el panel queda deshabilitado y lo indica en la pantalla de login.

## 5. Ejecución del proyecto

```bash
# Linux / macOS
.venv/bin/python app.py
# o
bash scripts/run_local.sh

# Windows
.venv\Scripts\python app.py
```

Con la configuración por defecto la aplicación escucha en `http://127.0.0.1:8000`:

- Juego: <http://127.0.0.1:8000/>
- Panel administrativo: <http://127.0.0.1:8000/admin>

Variables de entorno disponibles:

| Variable | Uso | Valor por defecto |
|---|---|---|
| `SECRET_KEY` | Clave para firmar sesiones (obligatoria en producción) | Temporal aleatoria (solo desarrollo) |
| `ADMIN_PASSWORD_HASH` | Hash PBKDF2 de la contraseña admin (recomendado) | — |
| `ADMIN_PASSWORD` | Contraseña admin en texto (alternativa si no hay hash) | — |
| `GAME_DURATION_MINUTES` | Duración de la partida en minutos (1–240) | `40` |
| `GAME_DURATION_SECONDS` | Duración en segundos (anula la anterior; útil para pruebas) | — |
| `DATABASE_PATH` | Ruta del archivo SQLite | `instance/escapeos.db` |
| `APP_HOST` | Interfaz de escucha | `127.0.0.1` |
| `APP_PORT` | Puerto de escucha | `8000` |
| `APP_DEBUG` | `1` activa el modo depuración de Flask (solo desarrollo) | `0` |

---

## 6. Reglas del juego y soluciones de referencia

Puntuación por sala: base − penalización de pista (si se usó). Total máximo: **600**.

| Sala | Tema | Base | Pista | Respuesta(s) aceptada(s) |
|---|---|---|---|---|
| 1 | Procesos de Linux | 100 | −25 | `kill -9 812` (también `kill -SIGKILL 812`, `kill -s 9 812`, `pkill -9 loop.sh`, `killall -9 loop.sh`…) |
| 2 | Administración de memoria | 120 | −30 | `788` (página 5, desplazamiento 20, marco 3 → 3 × 256 + 20) |
| 3 | Interbloqueos | 140 | −35 | Cualquier secuencia segura, por ejemplo `P1, P3, P4, P2, P0` o `P1, P3, P0, P2, P4` |
| 4 | Permisos de archivos Linux | 110 | −30 | `750` o `0750` |
| 5 | Servicios de Linux | 130 | −35 | `systemctl enable --now escape-gate` o `systemctl start escape-gate && systemctl enable escape-gate` |

> Las soluciones se incluyen aquí como referencia para el profesorado. En la interfaz las pistas solo se muestran si el jugador las solicita (y restan puntos).

Estas pruebas de la asignatura se han recibido y respetan lo pedido: apodo único, partidas individuales, temporizador configurable, mínimo cinco salas en orden, validación en servidor, pistas que restan puntos, persistencia al recargar, base de datos con jugadores/avances/errores/pistas/puntuaciones, panel protegido, ranking, CSV y borrado de partidas.

---

## 7. Esquema de base de datos

- `players`: `id`, `nickname`, `nickname_key` (único, sin distinguir mayúsculas), `token` (único, para la sesión), `created_at`.
- `games`: `id`, `player_id`, `status` (`active`/`completed`/`expired`), `current_room` (salas resueltas), `score`, `hints_used`, `errors`, `started_at`, `expires_at`, `finished_at`, `duration_seconds`, `last_seen_at`.
- `room_progress`: `game_id`, `room_id`, `hint_used`, `errors`, `solved`, `points_awarded`, `solved_at` (único por partida y sala).

Fechas en UTC (ISO 8601). Claves foráneas activas con borrado en cascada (`ON DELETE CASCADE`). Modo WAL para permitir lecturas concurrentes con Gunicorn.

### API principal

| Método y ruta | Descripción |
|---|---|
| `GET /`, `/jugar`, `/victoria`, `/admin` | Páginas |
| `POST /api/players/start` | Crea jugador y partida con un apodo único |
| `GET /api/game/state` | Estado completo de la partida (401 sin sesión) |
| `GET /api/game/summary` | Resumen ligero de la sesión (siempre 200) |
| `POST /api/game/answer` | Envía una respuesta; el servidor la valida |
| `POST /api/game/hint` | Revela la pista de la sala actual |
| `POST /api/game/restart` | Nueva partida tras completar o expirar |
| `GET /api/ranking` | Top 10 público |
| `POST /api/admin/login` · `POST /api/admin/logout` | Sesión administrativa |
| `GET /api/admin/session` | Estado de la sesión admin |
| `GET /api/admin/overview` | Estadísticas y todas las partidas con detalle |
| `DELETE /api/admin/games/<id>` | Borra una partida (requiere CSRF) |
| `GET /api/admin/export.csv` | Descarga CSV de resultados |

---

## 8. Despliegue en Ubuntu Server 22.04 LTS o posterior

La guía con **todos los comandos paso a paso** está en [`deploy/DEPLOY_UBUNTU.md`](deploy/DEPLOY_UBUNTU.md). Resumen:

### Opción automática

```bash
cd ~/escape-os
sudo bash scripts/setup_ubuntu.sh
```

El script instala paquetes, crea el usuario `escapeos`, copia la aplicación a `/opt/escape-os`, crea el entorno virtual, prepara `/var/lib/escapeos`, genera `/etc/escape-os/escapeos.env` (permisos 600) con `SECRET_KEY` aleatoria y el hash de la contraseña que se pide por teclado, inicializa la base de datos, instala systemd y Nginx, y activa UFW.

### IP fija (Netplan)

```bash
ip link                                   # nombre de la interfaz (por ejemplo ens33)
sudo nano /etc/netplan/00-installer-config.yaml
```

```yaml
network:
  version: 2
  renderer: networkd
  ethernets:
    ens33:
      dhcp4: no
      addresses: [192.168.1.50/24]
      routes:
        - to: default
          via: 192.168.1.1
      nameservers:
        addresses: [8.8.8.8, 1.1.1.1]
```

```bash
sudo netplan try && sudo netplan apply
```

### Archivo de entorno (permisos 600)

`/etc/escape-os/escapeos.env`:

```ini
SECRET_KEY=<clave aleatoria de 64 caracteres hexadecimales>
ADMIN_PASSWORD_HASH=<hash generado con scripts/generate_admin_hash.py>
GAME_DURATION_MINUTES=40
DATABASE_PATH=/var/lib/escapeos/escapeos.db
APP_HOST=127.0.0.1
APP_PORT=8000
```

```bash
sudo chown root:root /etc/escape-os/escapeos.env
sudo chmod 600 /etc/escape-os/escapeos.env
```

`systemd` lee este archivo como root antes de iniciar el proceso con el usuario `escapeos`.

### Configuración de systemd (`/etc/systemd/system/escape-os.service`)

```ini
[Unit]
Description=ESCAPE OS - El desafio del sistema (Flask + Gunicorn)
After=network-online.target
Wants=network-online.target
StartLimitIntervalSec=0

[Service]
Type=simple
User=escapeos
Group=escapeos
WorkingDirectory=/opt/escape-os
EnvironmentFile=/etc/escape-os/escapeos.env
ExecStart=/opt/escape-os/venv/bin/gunicorn --config /opt/escape-os/gunicorn.conf.py wsgi:app
Restart=always
RestartSec=3
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=full
ProtectHome=true
ProtectKernelTunables=true
ProtectControlGroups=true
RestrictSUIDSGID=true
LockPersonality=true
ReadWritePaths=/var/lib/escapeos
UMask=0027

[Install]
WantedBy=multi-user.target
```

- Se ejecuta con el usuario **sin privilegios** `escapeos`.
- `Restart=always` y `RestartSec=3` reinician la aplicación si falla.
- `WantedBy=multi-user.target` + `systemctl enable` la arrancan automáticamente al reiniciar Ubuntu.
- Escucha únicamente en `127.0.0.1:8000` (definido en `gunicorn.conf.py`).
- `gunicorn.conf.py` usa 2 procesos con 4 hilos cada uno (`gthread`): 8 peticiones concurrentes, suficiente para 10 jugadores simultáneos sobre SQLite en modo WAL.

```bash
sudo cp /opt/escape-os/deploy/escape-os.service /etc/systemd/system/escape-os.service
sudo systemctl daemon-reload
sudo systemctl enable --now escape-os.service
```

### Configuración de Nginx (`/etc/nginx/sites-available/escape-os`)

```nginx
server {
    listen 80 default_server;
    server_name _;

    access_log /var/log/nginx/escape-os-access.log;
    error_log  /var/log/nginx/escape-os-error.log;

    client_max_body_size 1m;
    server_tokens off;

    gzip on;
    gzip_min_length 512;
    gzip_types text/css application/javascript application/json image/svg+xml text/plain;

    location /static/ {
        alias /opt/escape-os/static/;
        access_log off;
        expires 7d;
        add_header Cache-Control "public, max-age=604800";
        add_header X-Content-Type-Options "nosniff" always;
        try_files $uri =404;
    }

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $remote_addr;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_connect_timeout 5s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
    }
}
```

```bash
sudo cp /opt/escape-os/deploy/nginx-escape-os.conf /etc/nginx/sites-available/escape-os
sudo ln -sf /etc/nginx/sites-available/escape-os /etc/nginx/sites-enabled/escape-os
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t && sudo systemctl enable --now nginx && sudo systemctl reload nginx
```

Acceso: `http://IP_DEL_SERVIDOR` (juego) y `http://IP_DEL_SERVIDOR/admin` (panel).

### Configuración de UFW

```bash
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow OpenSSH
sudo ufw allow 80/tcp
sudo ufw --force enable
sudo ufw status verbose
```

### Permisos de archivos relevantes

```bash
sudo chown -R root:escapeos /opt/escape-os
sudo chmod -R u=rwX,g=rX,o= /opt/escape-os
sudo chgrp -R www-data /opt/escape-os/static
sudo chmod o+x /opt/escape-os
sudo find /opt/escape-os/static -type d -exec chmod o+x {} +
sudo chown -R escapeos:escapeos /var/lib/escapeos && sudo chmod 750 /var/lib/escapeos
sudo chown root:root /etc/escape-os/escapeos.env && sudo chmod 600 /etc/escape-os/escapeos.env
```

Detalle importante: `/opt/escape-os` es accesible en lectura/ejecución por el grupo `escapeos` (la aplicación) y solo se permite atravesar el directorio a `www-data`, que lee `static/` por pertenencia al grupo. La base de datos es escribible únicamente por `escapeos`.

---

## 9. Comandos para comprobar el funcionamiento

```bash
# Servicio y Nginx activos y habilitados al arranque
systemctl is-active escape-os.service nginx
systemctl is-enabled escape-os.service nginx

# La aplicación escucha SOLO en 127.0.0.1:8000 (no en 0.0.0.0)
ss -tlnp | grep 8000

# Nginx escucha en el puerto 80
ss -tlnp | grep ':80 '

# Respuesta HTTP por el puerto 80
curl -I http://127.0.0.1/
curl -s http://127.0.0.1/api/ranking
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1/static/css/base.css

# Desde otro equipo de la red
curl -I http://IP_DEL_SERVIDOR/

# Permisos del entorno y de la base de datos
ls -l /etc/escape-os/escapeos.env          # -rw------- root root
ls -ld /var/lib/escapeos /var/lib/escapeos/escapeos.db

# Firewall
sudo ufw status verbose

# Reinicio automático si la aplicación falla
sudo systemctl kill -s SIGKILL escape-os.service
sleep 5
systemctl is-active escape-os.service      # debe volver a "active"

# Arranque automático tras reiniciar Ubuntu
sudo reboot
# (tras el reinicio)
systemctl is-active escape-os.service nginx
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1/

# Registros
journalctl -u escape-os.service -n 60 --no-pager
tail -n 30 /var/log/nginx/escape-os-error.log
```

---

## 10. Pruebas realizadas

> Las capturas reales del despliegue en Ubuntu Server se documentan en [`EVIDENCIAS.md`](EVIDENCIAS.md).

Las pruebas se ejecutaron sobre el proyecto con **Windows 11, Python 3.14.2 y Flask 3.1.3** (servidor de desarrollo de Flask, ya que Gunicorn no se ejecuta en Windows) y **Chrome sin cabeza**. Los archivos de despliegue de Ubuntu se prepararon y revisaron, pero **no se han ejecutado en un servidor Ubuntu real** en este entorno.

### 10.1 Pruebas unitarias de validadores

```bash
python -m unittest discover -s tests -p "test_*.py" -v
```

Resultado: **12/12 pruebas superadas**. Cubren las variantes válidas e inválidas de las cinco salas, que las salas públicas no exponen respuestas/pistas/validadores, y que el total es de 5 salas y 600 puntos.

### 10.2 Pruebas HTTP reales contra el servidor en ejecución

```bash
# Servidor de pruebas principal (40 min, hash de contraseña admin)
python tests/smoke_test.py --base-url http://127.0.0.1:8000 --admin-password "AdminPass_2026" --suite main

# Servidor de pruebas de expiración (arrancado con GAME_DURATION_SECONDS=5)
python tests/smoke_test.py --base-url http://127.0.0.1:8001 --admin-password "ExpiryAdmin_2026" --suite expiry
```

Resultado: **132/132 comprobaciones superadas** en la suite principal y **13/13** en la de expiración:

- Las 4 páginas y todos sus recursos estáticos responden 200; rutas inexistentes 404; cabeceras CSP y de seguridad presentes.
- Apodos inválidos y duplicados (incluidas mayúsculas/minúsculas) rechazados; 401 sin sesión.
- Salas bloqueadas rechazadas (403) antes de tiempo; ningún dato sensible en el estado.
- Dos partidas completas: 575 pts (pista en sala 1, 5 errores) y 565 pts (pista en sala 3, secuencias seguras distintas, formatos alternativos válidos).
- Persistencia del estado tras “recargar” (nueva petición con la misma sesión) y aislamiento entre sesiones.
- Ranking público ordenado e inclusión de nuevos jugadores.
- Panel admin: 401 sin sesión, 401 con contraseña incorrecta, login correcto, estadísticas, detalle por sala, CSV con BOM y 33 columnas, borrado sin CSRF (403), con CSRF incorrecto (403) y con CSRF correcto (200), apodo liberado tras borrar, cierre de sesión.
- Expiración: partida marcada `expired`, respuestas y pistas rechazadas (409), reinicio con temporizador renovado, y visualización/borrado desde el panel.

### 10.3 Prueba de concurrencia (10 jugadores simultáneos)

```bash
python tests/concurrency_test.py --base-url http://127.0.0.1:8000 --admin-password "AdminPass_2026" --players 10
```

Resultado: **4/4 comprobaciones superadas**. Diez clientes HTTP independientes inician partida, resuelven las cinco salas en paralelo (con pistas y errores intercalados), conservan su puntuación tras recargar, aparecen en el ranking y se limpian desde el panel. Tiempo total medido: alrededor de 1 segundo con el servidor de desarrollo en Windows (0,94 s y 1,04 s en dos ejecuciones); en Ubuntu Server la unidad usa Gunicorn con 2 procesos x 4 hilos y SQLite en modo WAL con `busy_timeout` de 15 s.

### 10.4 Prueba de interfaz real en Chrome

```bash
# Con el servidor principal en marcha y ADMIN_PASSWORD=AdminPass_2026
node tests/browser_test.mjs
# Opcional: guardar capturas -> SHOT_DIR=instance/shots
```

Resultado: **82/82 comprobaciones superadas**, sin errores de JavaScript:

- Portada, inicio de partida desde el formulario y HUD (temporizador, puntos, pistas, errores).
- Recorrido completo de las 5 salas haciendo clic en la interfaz: pista, respuesta incorrecta, respuesta correcta, modal de sala superada, fichas de comando, secuencia, panel de permisos interactivo y avance de sala.
- Recarga real de la página (F5) en la sala 2: se conservan sala, puntos, pistas, errores y apodo.
- Pantalla de victoria con 575 puntos, posición, tiempo y desglose.
- Panel admin: contraseña incorrecta y correcta, estadísticas, tabla, detalle desplegable, orden, búsqueda, descarga real del CSV (archivo comprobado), eliminación con confirmación y cierre de sesión.
- Se revisaron capturas de pantalla de portada, salas 1, 3 y 4, modal, victoria y panel para validar el diseño; la prueba comprueba además estilos calculados (por ejemplo, que el desglose de victoria se renderiza en rejilla).

### 10.5 Comprobaciones no realizadas

- No se ejecutó el despliegue en un Ubuntu Server real: `systemd`, Nginx, UFW, Netplan y Gunicorn no se pudieron arrancar en el entorno de pruebas Windows. Los archivos están revisados y la guía `deploy/DEPLOY_UBUNTU.md` describe su verificación. Las capturas reales se añaden en `EVIDENCIAS.md`.
- No se probaron varios navegadores ni dispositivos móviles físicos; el diseño adaptable se implementó con puntos de ruptura CSS a 1020, 980, 860, 720, 640 y 560 px.

---

## 11. Funcionamiento interno (resumen)

1. El jugador envía su apodo a `POST /api/players/start`. El servidor valida el formato, comprueba unicidad (clave sin distinguir mayúsculas), crea el jugador con un token aleatorio y una partida con `started_at` y `expires_at` (ahora + duración). La sesión Flask guarda el token y el id de partida.
2. Al cargar `/jugar`, el cliente pide `GET /api/game/state`. El servidor calcula el estado (incluida la expiración por reloj), las salas resueltas/actual/bloqueadas y la sala pública actual sin secretos.
3. Cada respuesta se envía a `POST /api/game/answer`. El servidor comprueba: partida activa, tiempo no agotado, que la sala sea la actual, y valida la respuesta con el validador correspondiente. Si es incorrecta suma un error; si es correcta guarda puntos (base − pista), avanza `current_room`, recalcula la puntuación y, en la quinta sala, marca la partida como completada con `finished_at` y `duration_seconds`.
4. `POST /api/game/hint` marca la pista de la sala actual (una sola vez) y devuelve el texto de la pista. La penalización se aplica al resolver la sala.
5. El temporizador del cliente se sincroniza con el servidor cada 20 segundos y al volver a la pestaña. Si el servidor detecta expiración, cualquier respuesta o pista devuelve `409 expired`.
6. El panel administrativo usa una sesión y un token CSRF propios. Los datos se sirven desde `GET /api/admin/overview`; el CSV se genera con el módulo `csv` (separador `;`, BOM UTF-8, fin de línea CRLF).

---

## 12. Mantenimiento

```bash
# Ver registros en tiempo real
sudo journalctl -u escape-os.service -f

# Reiniciar tras actualizar el código
sudo rsync -a --delete --exclude '.venv' --exclude 'instance' --exclude '.env' --exclude '*.zip' ./ /opt/escape-os/
sudo chown -R root:escapeos /opt/escape-os && sudo chmod -R u=rwX,g=rX,o= /opt/escape-os
sudo systemctl restart escape-os.service

# Copia de seguridad de la base de datos
sudo cp /var/lib/escapeos/escapeos.db /root/escapeos-$(date +%F).db

# Cambiar la contraseña del panel
sudo /opt/escape-os/venv/bin/python /opt/escape-os/scripts/generate_admin_hash.py
sudo nano /etc/escape-os/escapeos.env     # actualiza ADMIN_PASSWORD_HASH
sudo systemctl restart escape-os.service
```

## 13. Notas y limitaciones

- El acceso es HTTP en la red local (requisito de la práctica: `http://IP_DEL_SERVIDOR`, puerto 80). Si se publica en Internet, debe añadirse HTTPS (por ejemplo, con Certbot) y activar `SESSION_COOKIE_SECURE`.
- SQLite está en modo WAL con `busy_timeout` de 15 s y `synchronous=NORMAL`; soporta con holgura 10 jugadores simultáneos. Gunicorn usa 2 procesos x 4 hilos (`gthread`) en `gunicorn.conf.py`.
- Nginx reemplaza `X-Forwarded-For` por la IP real del cliente y la aplicación usa `ProxyFix` (un proxy) para que el límite de intentos y el registro usen la IP del jugador.
- El limitador de intentos de login administrativo es por proceso y en memoria; con 2 workers cada proceso lleva su propia cuenta (sigue ofreciendo protección básica).
- El apodo es único mientras exista el jugador; al borrar su última partida desde el panel, el apodo queda libre.
- Para pruebas de expiración se puede usar `GAME_DURATION_SECONDS` (mínimo 5 segundos); en producción se usa `GAME_DURATION_MINUTES`.
