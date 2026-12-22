# Informe técnico: ESCAPE OS

**Proyecto:** ESCAPE OS: El desafío del sistema  
**Asignatura:** Sistemas Operativos  
**Estudiante:** Jessica Ortiz  
**Tecnologías principales:** Python, Flask, SQLite, HTML5, CSS3, JavaScript, Gunicorn, Nginx y systemd.

## 1. Resumen

ESCAPE OS es una aplicación web de tipo escape room educativo. El jugador escribe un apodo único, inicia una partida con temporizador y resuelve cinco salas relacionadas con sistemas operativos: procesos de Linux, administración de memoria, interbloqueos, permisos de archivos y servicios de Linux. Cada respuesta se valida en el servidor. El progreso se guarda en SQLite y se conserva al recargar la página. Al completar las cinco salas se muestra la puntuación final y la posición en el ranking. Un panel administrativo permite consultar el avance, los errores, las pistas, las puntuaciones y los tiempos, exportar un CSV y borrar partidas.

## 2. Objetivo

Construir una aplicación web completa que refuerce los conceptos de sistemas operativos mediante un juego y que, al mismo tiempo, demuestre buenas prácticas de administración de servidores: separación de responsabilidades, validación en el servidor, protección de credenciales, base de datos persistente, servicio gestionado por systemd, proxy inverso con Nginx y firewall con UFW.

## 3. Alcance

El proyecto incluye:

- Juego individual para un jugador por sesión, con cinco salas progresivas.
- Ranking público con la mejor partida completada de cada jugador.
- Panel administrativo protegido por contraseña y con token CSRF.
- Base de datos SQLite con modo WAL.
- Archivos de configuración y scripts para Ubuntu Server.
- Pruebas unitarias, HTTP, de concurrencia con diez jugadores y de interfaz real en Chrome.

No incluye registro de usuarios con correo, recuperación de contraseñas, cuentas multijugador ni conexiones HTTPS. El despliegue está pensado para una red local mediante `http://IP_DEL_SERVIDOR` en el puerto 80.

## 4. Descripción funcional

1. **Inicio:** la portada muestra el ranking de los diez mejores jugadores, las características del juego y el campo de apodo.
2. **Partida:** el servidor crea el jugador y la partida, guarda el token en la sesión y controla el temporizador.
3. **Salas:** cada sala presenta una historia, una pista visual, una actividad interactiva, un campo de respuesta, un botón de comprobación y una pista opcional que resta puntos.
4. **Validación:** el servidor comprueba que la partida esté activa, que el tiempo no haya expirado y que la sala sea la actual. Después valida la respuesta con el validador correspondiente.
5. **Final:** al resolver la quinta sala se calcula la puntuación, se registra la duración y se muestra la pantalla de victoria.
6. **Administración:** el panel muestra estadísticas, la tabla de partidas, el detalle por sala, filtros, orden, búsqueda, descarga CSV y borrado con confirmación.

## 5. Arquitectura resumida

La aplicación se organiza en capas:

- **Presentación:** plantillas HTML y archivos estáticos propios (`templates/`, `static/`).
- **Aplicación:** `app.py` define las rutas de páginas y de la API; `services/` contiene la lógica del juego, las salas, la administración y la seguridad.
- **Datos:** `database.py` crea la conexión y el esquema; `models.py` contiene las consultas SQL parametrizadas.
- **Despliegue:** Gunicorn ejecuta Flask en `127.0.0.1:8000`; Nginx publica el puerto 80 y sirve los archivos estáticos; systemd mantiene el servicio activo; UFW restringe el acceso.

El diagrama está en [`../IMAGENES/arquitectura.png`](../IMAGENES/arquitectura.png). El detalle está en [06. Arquitectura del sistema](06-Arquitectura-del-Sistema.md).

## 6. Base de datos

SQLite almacena tres tablas:

- `players`: jugadores con apodo único (sin distinguir mayúsculas) y token de sesión.
- `games`: partidas con estado (`active`, `completed`, `expired`), puntuación, errores, pistas, fechas y duración.
- `room_progress`: avance por partida y sala, con pista usada, errores, resolución, puntos y fecha.

Las claves foráneas tienen borrado en cascada. Cada conexión activa `foreign_keys`, `busy_timeout=15000`, `journal_mode=WAL` y `synchronous=NORMAL`.

## 7. Seguridad

- Las respuestas, pistas y validadores nunca se envían al navegador antes de tiempo.
- La contraseña administrativa se guarda como hash PBKDF2-SHA256 en variables de entorno; también se admite comparación en tiempo constante con `ADMIN_PASSWORD`.
- Las operaciones de escritura del panel exigen token CSRF.
- Existe límite de intentos de login administrativo y de creación de partidas por IP.
- Las consultas usan parámetros. La única interpolación dinámica usa una lista blanca de columnas.
- Las cookies son `HttpOnly` y `SameSite=Lax`.
- Se envían cabeceras `Content-Security-Policy`, `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy` y `Cache-Control: no-store`.
- El frontend construye el HTML con `textContent` y `createElement`.
- Nginx reemplaza `X-Forwarded-For` por la IP real y Flask usa `ProxyFix` para confiar en un solo proxy.

## 8. Despliegue previsto en Ubuntu Server

El servicio systemd ejecuta Gunicorn con el usuario sin privilegios `escapeos`. Gunicorn escucha solo en `127.0.0.1:8000` con dos procesos y cuatro hilos. Nginx atiende el puerto 80, sirve `static/` y envía el resto al puerto 8000. La base de datos se guarda en `/var/lib/escapeos/escapeos.db` y las credenciales en `/etc/escape-os/escapeos.env` con permisos `600`. UFW permite solo SSH y HTTP.

La guía completa está en [`../ESCAPE-OS/deploy/DEPLOY_UBUNTU.md`](../ESCAPE-OS/deploy/DEPLOY_UBUNTU.md) y el resumen en [09. Despliegue en Ubuntu Server](09-Despliegue-en-Ubuntu-Server.md).

## 9. Pruebas y resultados

En el entorno de desarrollo Windows 11 con Python 3.14.2 y Flask 3.1.3 se ejecutaron:

| Prueba | Resultado |
|---|---|
| Unitarias de validadores | 12/12 |
| HTTP principal contra servidor | 132/132 |
| HTTP de expiración | 13/13 |
| Concurrencia con 10 jugadores | 4/4 |
| Interfaz real en Chrome | 82/82 |
| Sintaxis del script de instalación | Correcta |

El detalle, los comandos y las limitaciones están en [08. Pruebas realizadas](08-Pruebas-Realizadas.md). No se ejecutó el despliegue en un Ubuntu Server real; Gunicorn, systemd, Nginx, UFW y Netplan no se pudieron probar en Windows.

## 10. Limitaciones

- El acceso es HTTP en red local; no hay certificado TLS.
- El limitador de intentos es por proceso y en memoria; con dos workers cada proceso lleva su cuenta.
- SQLite es adecuado para el aula y diez jugadores, pero no para gran escala.
- Las capturas de Ubuntu Server quedan pendientes hasta realizar la instalación real.

## 11. Conclusiones

El proyecto integra los contenidos de la asignatura en una aplicación funcional y verificable. La lógica está separada por capas, la validación ocurre en el servidor, las credenciales no están en el código y el progreso persiste en una base de datos. Las pruebas automáticas confirman el flujo completo, la seguridad básica y el soporte de diez jugadores concurrentes en el entorno local. Como trabajo pendiente queda ejecutar la guía de despliegue en Ubuntu Server y agregar las capturas reales en `EVIDENCIAS.md` e `IMAGENES/`.
