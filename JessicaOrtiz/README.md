# Proyecto ESCAPE OS · Jessica Ortiz

**Estudiante:** Jessica Ortiz  
**Asignatura:** Sistemas Operativos  
**Ubicación en el repositorio:** `JessicaOrtiz/`

## Presentación

**ESCAPE OS: El desafío del sistema** es un escape room web de temática tecnológica sobre sistemas operativos, Linux y ciberseguridad. El jugador escribe un apodo único, inicia una partida con temporizador y supera cinco salas en orden. Las respuestas se validan en el servidor, cada pista resta puntos y el progreso se guarda en SQLite. Incluye pantalla de victoria, ranking público y un panel administrativo protegido por contraseña.

El proyecto está desarrollado con **Python + Flask**, **SQLite**, **HTML5/CSS3/JavaScript**, **Gunicorn**, **Nginx** y **systemd**, y está preparado para desplegarse en **Ubuntu Server 22.04 LTS o posterior**.

## Carpetas del proyecto

| Carpeta | Contenido |
|---|---|
| [`ESCAPE-OS/`](ESCAPE-OS/) | Código completo y funcional del juego, pruebas, scripts y archivos de despliegue. Incluye el [README del proyecto](ESCAPE-OS/README.md). |
| [`DOCUMENTACION/`](DOCUMENTACION/) | Informe técnico, instalación, manuales de usuario y administración, explicación de las cinco salas, arquitectura, requisitos, pruebas y guía de despliegue en Ubuntu Server. |
| [`IMAGENES/`](IMAGENES/) | Capturas reales de la aplicación, diagrama de arquitectura y notas sobre las evidencias pendientes de Ubuntu Server. |

## Enlaces rápidos

- [Documentación completa](DOCUMENTACION/README.md)
- [Manual de usuario](DOCUMENTACION/03-Manual-de-Usuario.md)
- [Manual de administración](DOCUMENTACION/04-Manual-de-Administracion.md)
- [Explicación de las cinco salas](DOCUMENTACION/05-Explicacion-de-las-Cinco-Salas.md)
- [Arquitectura del sistema](DOCUMENTACION/06-Arquitectura-del-Sistema.md)
- [Pruebas realizadas](DOCUMENTACION/08-Pruebas-Realizadas.md)
- [Despliegue en Ubuntu Server](DOCUMENTACION/09-Despliegue-en-Ubuntu-Server.md)
- [Galería de imágenes](IMAGENES/README.md)

## Estado de las pruebas

Las pruebas locales (unitarias, HTTP, concurrencia de 10 jugadores y navegador) se ejecutaron en Windows. El despliegue en Ubuntu Server está documentado y los archivos están listos, pero **no se ha ejecutado todavía en un servidor Ubuntu real**. Las capturas de esa instalación quedan pendientes en [`ESCAPE-OS/EVIDENCIAS.md`](ESCAPE-OS/EVIDENCIAS.md).

## Trabajos anteriores

En esta misma carpeta se conservan sin cambios los archivos del proyecto anterior de la asignatura (SistemaWeb): `app.py`, `templates/`, `static/`, `deploy/`, `requirements.txt`, `presentacion.html` e `Informe.md`. Su documentación original está en [`README-SistemaWeb.md`](README-SistemaWeb.md).
