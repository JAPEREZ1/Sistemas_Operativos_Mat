# Requisitos y tecnologías

## 1. Requisitos funcionales

| Código | Requisito | Estado |
|---|---|---|
| RF-01 | Inicio de partida con apodo único, sin registro. | Implementado |
| RF-02 | Validación de apodo (3–16 caracteres, caracteres permitidos, unicidad sin distinguir mayúsculas). | Implementado |
| RF-03 | Temporizador configurable de 40 minutos por defecto, con expiración en servidor. | Implementado |
| RF-04 | Cinco salas progresivas en orden con temática de sistemas operativos. | Implementado |
| RF-05 | Validación de respuestas siempre en el servidor. | Implementado |
| RF-06 | Pistas opcionales que restan puntos al resolver la sala. | Implementado |
| RF-07 | Registro de errores por partida y por sala. | Implementado |
| RF-08 | Persistencia del progreso al recargar la página. | Implementado |
| RF-09 | Pantalla de victoria con puntuación, tiempo, pistas, errores y desglose. | Implementado |
| RF-10 | Ranking público con la mejor partida de cada jugador (máximo 10). | Implementado |
| RF-11 | Panel administrativo protegido por contraseña. | Implementado |
| RF-12 | Estadísticas, búsqueda, filtros, orden y detalle por partida. | Implementado |
| RF-13 | Exportación de resultados en CSV. | Implementado |
| RF-14 | Borrado de partidas con confirmación y liberación del apodo. | Implementado |
| RF-15 | Despliegue en Ubuntu Server con Gunicorn, Nginx, systemd, UFW y Netplan. | Archivos preparados; pendiente de ejecutar en el servidor real |
| RF-16 | Soporte para al menos 10 jugadores simultáneos. | Probado localmente con 10 clientes HTTP |

## 2. Requisitos no funcionales

- **Seguridad:** credenciales fuera del código, hash PBKDF2, CSRF, límite de intentos, CSP, consultas parametrizadas, cookies `HttpOnly` y `SameSite=Lax`.
- **Disponibilidad:** systemd con `Restart=always` y arranque automático.
- **Rendimiento:** SQLite con WAL, `synchronous=NORMAL` y `busy_timeout=15000`; Gunicorn con 2 procesos y 4 hilos.
- **Portabilidad:** funciona en Linux, macOS y Windows en local (sin Gunicorn en Windows).
- **Mantenibilidad:** separación en servicios, modelos, plantillas y estáticos; documentación y pruebas incluidas.
- **Usabilidad:** diseño adaptable, mensajes claros, actividades interactivas sin librerías externas, funcionamiento sin Internet.
- **Persistencia:** base de datos fuera del código en Ubuntu (`/var/lib/escapeos/escapeos.db`).
- **Trazabilidad:** registro en journal y en archivos de Nginx.

## 3. Tecnologías

| Capa | Tecnología | Versión o nota |
|---|---|---|
| Lenguaje backend | Python | Probado con 3.14.2; compatible con 3.10+ de Ubuntu 22.04 |
| Framework web | Flask | 3.1.3 (requisito `>=3.0,<4.0`) |
| Entorno | python-dotenv | `>=1.0,<2.0` |
| Servidor WSGI | Gunicorn | `>=22.0,<24.0` (solo Linux; no se instala en Windows) |
| Base de datos | SQLite | Módulo `sqlite3` estándar, modo WAL |
| Servidor web | Nginx | Proxy inverso y archivos estáticos |
| Gestión de servicios | systemd | Unidad `escape-os.service` |
| Firewall | UFW | SSH y HTTP |
| Red | Netplan | IP fija de ejemplo en `deploy/netplan-example.yaml` |
| Frontend | HTML5, CSS3, JavaScript | Propio, sin frameworks ni CDN |
| Pruebas unitarias | unittest | Biblioteca estándar |
| Pruebas HTTP | smoke_test.py y concurrency_test.py | Cliente propio con `urllib` |
| Prueba de navegador | Chrome sin cabeza + CDP | Node.js 22, sin paquetes npm |

## 4. Requisitos de hardware y software

### Desarrollo local

- CPU y RAM suficientes para Python y un navegador moderno.
- Python 3.10 o posterior.
- Aproximadamente 30 MB de código, más el entorno virtual.
- Navegador Chrome o Chromium actualizado para la interfaz.

### Ubuntu Server

- Ubuntu Server 22.04 LTS o posterior.
- 1 vCPU y 1 GB de RAM como mínimo orientativo para diez jugadores.
- Python 3, Nginx, UFW, rsync y curl.
- Espacio libre para el proyecto y la base de datos SQLite.

## 5. Puertos y red

| Servicio | Dirección | Puerto |
|---|---|---|
| Nginx | `0.0.0.0` | 80 (HTTP público) |
| Gunicorn | `127.0.0.1` | 8000 (solo local) |
| SSH | Interfaz de red | 22 (permitido en UFW) |

No se expone Gunicorn fuera de localhost. El acceso público es HTTP en la red local. Si se publica en Internet, debe añadirse HTTPS.

## 6. Variables de entorno

| Variable | Obligatoria en producción | Descripción |
|---|---|---|
| `SECRET_KEY` | Sí | Clave aleatoria para firmar sesiones. |
| `ADMIN_PASSWORD_HASH` | Recomendada | Hash PBKDF2-SHA256 de la contraseña administrativa. |
| `ADMIN_PASSWORD` | Alternativa | Contraseña en texto si no se usa hash. |
| `GAME_DURATION_MINUTES` | No | Duración en minutos (1–240), por defecto 40. |
| `GAME_DURATION_SECONDS` | No | Duración en segundos para pruebas (mínimo 5). |
| `DATABASE_PATH` | En producción | Ruta de SQLite; por defecto `instance/escapeos.db`. |
| `APP_HOST` | No | Interfaz de escucha; por defecto `127.0.0.1`. |
| `APP_PORT` | No | Puerto; por defecto `8000`. |
| `APP_DEBUG` | No | `1` en desarrollo; `0` en producción. |

Las plantillas `.env.example` y `deploy/escapeos.env.example` no contienen credenciales reales.

## 7. Archivos que no se versionan

- `.env` y cualquier archivo de secretos.
- `.venv/`, `venv/`, `__pycache__/` y archivos `.pyc`.
- Bases de datos locales o de prueba (`*.db`, `*.sqlite*`, carpeta `instance/`).
- Archivos `.log`, `.zip`, cachés y temporales.
- Configuración personal de IDE.
- Copias duplicadas del proyecto.

El `.gitignore` y el script `build_zip.py` aplican estas exclusiones. Las plantillas `.env.example` y `deploy/escapeos.env.example` sí se conservan.
