# Tuxito Cyber

**Estudiante:** Luis Anthony Illescas Montalván

**Asignatura:** Sistemas Operativos

## Qué hice

Desplegué mi gestor de tareas académicas en una máquina virtual con Ubuntu Server. La aplicación usa Flask y SQLite. Gunicorn ejecuta Flask en el puerto interno 8000 y Nginx recibe las visitas del navegador por el puerto 80. Para administrar el servidor desde Windows usé SSH por el puerto 22.

## Cómo fue el despliegue

1. Instalé los programas y preparé el usuario `tareas` y las carpetas para el código, los datos y los respaldos.
2. Copié el proyecto por SCP, instalé las dependencias en un entorno virtual y probé la ruta `/api/health`.
3. Configuré el servicio con systemd y conecté Nginx con Gunicorn. Dejé habilitados los puertos 22 y 80 en el firewall.
4. Revisé los registros, hice un respaldo de SQLite y programé las copias diarias con cron.
5. Guardé una tarea de prueba, reinicié Ubuntu y comprobé que `tareas` y Nginx arrancaran automáticamente. Para verificar la persistencia se puede volver a abrir el gestor y buscar esa misma tarea.

Durante la práctica, Apache estaba usando el puerto 80. Lo detuve para que Nginx pudiera arrancar. Gunicorn también necesitaba una carpeta temporal escribible y lo resolví con `PrivateTmp=true` en el servicio.

## Cómo se juega

Descarga [tuxito_cyber_laberinto.html](tuxito_cyber_laberinto.html) y ábrelo en tu navegador con doble clic. Funciona sin internet.

- **Batallas:** elige el movimiento correcto para vencer a cada Glitch. Son cinco batallas y empiezas con cinco corazones. Usa las flechas y Enter, o toca una opción y pulsa **Usar movimiento**.
- **Laberinto:** en cada una de las cinco salas, mueve a Tuxito con las flechas o con los botones de pantalla. Para avanzar, entra por la puerta que tenga la respuesta correcta.
- **Ver guía:** abre las diez etapas de la práctica, con sus comandos y comprobaciones. El botón **Sonido** permite apagar o encender los efectos.

Preparé el HTML con ayuda de IA y usé las situaciones de mi despliegue para las preguntas del juego.
