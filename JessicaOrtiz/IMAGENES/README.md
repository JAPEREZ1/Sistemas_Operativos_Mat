# Galería de imágenes de ESCAPE OS

Todas las capturas de la aplicación se tomaron del servidor local real con Chrome sin cabeza durante la prueba de interfaz `tests/browser_test.mjs` y una prueba complementaria de recorrido de salas. Los datos visibles son partidas de prueba creadas y borradas en una base SQLite temporal; no hay contraseñas ni datos personales.

## Diagrama de arquitectura

![Diagrama de arquitectura de ESCAPE OS](arquitectura.png)

También disponible en vectorial: [`arquitectura.svg`](arquitectura.svg).

## Capturas de la aplicación

| Archivo | Pantalla |
|---|---|
| [`01-portada-inicio.png`](01-portada-inicio.png) | Portada, inicio de partida y registro de apodo. |
| [`02-sala1-proceso-perdido.png`](02-sala1-proceso-perdido.png) | Sala 1: El proceso perdido (procesos de Linux). |
| [`03-sala1-superada.png`](03-sala1-superada.png) | Modal de sala superada con puntuación y penalización por pista. |
| [`04-sala2-memoria-oculta.png`](04-sala2-memoria-oculta.png) | Sala 2: La memoria oculta (paginación y dirección física). |
| [`05-sala3-bloqueo-sistema.png`](05-sala3-bloqueo-sistema.png) | Sala 3: El bloqueo del sistema (algoritmo del banquero). |
| [`06-sala4-permisos-secretos.png`](06-sala4-permisos-secretos.png) | Sala 4: Los permisos secretos (permisos de archivos Linux). |
| [`07-sala5-nucleo-sistema.png`](07-sala5-nucleo-sistema.png) | Sala 5: El núcleo del sistema (servicios de Linux con `systemctl`). |
| [`08-victoria.png`](08-victoria.png) | Pantalla de victoria con puntuación, tiempo y desglose. |
| [`09-ranking.png`](09-ranking.png) | Ranking público en la portada con partidas completadas. |
| [`10-admin-login.png`](10-admin-login.png) | Pantalla de acceso al panel administrativo (sin contraseña visible). |
| [`11-admin-panel.png`](11-admin-panel.png) | Panel administrativo con estadísticas, tabla y detalle por sala (datos de prueba). |

## Capturas pendientes de Ubuntu Server

No se incluyen capturas de la instalación ni de la ejecución en Ubuntu Server porque esa instalación **todavía no se ha realizado realmente**. Cuando se haga, deben agregarse las capturas reales de:

- IP fija con `ip -br a`.
- `systemctl status escape-os` activo y habilitado.
- `ufw status verbose` con SSH y HTTP.
- Configuración de Nginx y `nginx -t`.
- Juego abierto desde otro dispositivo con `http://IP`.
- Panel administrativo y ranking en el servidor.
- Persistencia después de reiniciar Ubuntu.

Los comandos exactos y los espacios para esas imágenes están en [`../ESCAPE-OS/EVIDENCIAS.md`](../ESCAPE-OS/EVIDENCIAS.md).
