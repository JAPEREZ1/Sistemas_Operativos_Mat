# Tarea 1: Guía HTML sobre el despliegue de un sistema web en Ubuntu Server

**Estudiante:** Juan Alejandro Bravo Peñarreta
**Fecha:** 14/12/2026

## Qué se pidió

Con base en la práctica [Tarea1.md](../../Tarea1.md) ("Publica tu propio sistema en un servidor Ubuntu"), la IA debía generar un HTML que explique el despliegue, con información necesaria y clave y con un juego didáctico sobre el mismo tema. Ese HTML se documenta en este `.md` y se sube con un PR.

**Archivo:** [despliegue-ubuntu-server.html](despliegue-ubuntu-server.html). Para usarlo hay que descargarlo y abrirlo en el navegador. Es un solo archivo, no necesita internet ni instalar nada.

![Portada](imagenes10/portada.png)

## Qué tiene el HTML

La guía sigue el mismo orden que la práctica del profesor y usa `miapp` como nombre genérico del proyecto:

| Sección | Qué explica | Lo interactivo |
|---|---|---|
| 1. Qué se construye | Los 10 requisitos del sistema (Flask, SQLite, dos tablas, CRUD, login, variables de entorno, `/api/health`, `DATA_DIR`, `requirements.txt`, interfaz) y la estructura mínima del proyecto | Una lista para marcar los requisitos que ya cumple tu sistema |
| 2. Las piezas | El camino de una visita: navegador → UFW → nginx :80 → Gunicorn :8000 → Flask → SQLite, además de systemd, el usuario del servicio y cron | Al tocar cada pieza se explica qué hace |
| 3. Antes de empezar | Instantánea, adaptador puente, cambiar `miapp`, la contraseña de sudo que no se ve | |
| 4. Las 10 etapas | Cada etapa con sus comandos, por qué se hace y cómo comprobar que salió bien | Una línea de tiempo desplegable |
| 5. El archivo `.service` | `User`, `EnvironmentFile`, `ExecStart`, `Restart=always`, `ProtectSystem`, `ReadWritePaths`… | Al tocar cada línea aparece su explicación |
| 6. Mini laboratorios | Permisos (`700`, `640`, `755`) y el formato de cron | Una calculadora de `chmod` y un traductor de cron a palabras |
| 7. Rompe y arregla | Los 4 retos: síntoma, dónde mirar y cómo arreglarlo | |
| 8. Entrega | Las 6 capturas pedidas y los criterios de evaluación | |

![El archivo .service explicado](imagenes10/servicio-anotado.png)

## El juego: "Sysadmin por un día"

La idea es que quien juega haga el despliegue en orden y entienda por qué cada paso va donde va.

- **Fase 1, construye el servidor (9 misiones):** en cada misión hay una situación y tres comandos. Solo uno es el correcto; los otros dos son errores típicos, como `chmod 777`, `systemctl start` sin `enable` o activar `ufw` antes de permitir el 22. Al acertar, la pieza se enciende en el dibujo de la VM, se abren los puertos y el navegador pasa de "No se puede acceder" a mostrar el sistema.
- **Fase 2, rompe y arregla (4 incidentes):** el servidor empieza a fallar (502, permisos, error de nginx, timeout) y hay que elegir con qué comando se diagnostica.
- Se empieza con 3 vidas. Cada error quita una, pero siempre se explica **por qué** ese comando está mal. Con la terminal de abajo se ve la salida de cada comando. Al final sale un rango según los puntos.

![El juego a mitad de partida](imagenes10/juego.png)

## Cómo lo hice

Le pasé a la IA el `Tarea1.md` y la pizarra, y le pedí un solo archivo HTML, sin librerías externas, que siguiera el orden de la práctica. Después lo revisé y lo probé en el navegador del computador y del celular: recorrí el juego completo, perdiendo vidas a propósito y ganando, y probé la calculadora de permisos y el traductor de cron.

## Lo que me llevo

Lo más útil fue el juego, porque obliga a pensar en el orden y no solo a copiar comandos. Por ejemplo: sin usuario y carpetas no hay dónde poner el código, `enable` es lo que hace que la app sobreviva al reinicio y el puerto 22 se abre antes de activar el firewall. También me quedó la regla para diagnosticar: un **502** quiere decir que nginx está bien y la app no, y un **timeout** apunta al firewall.
