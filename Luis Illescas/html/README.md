# Tuxito Cyber

**Estudiante:** Luis Anthony Illescas Montalván

**Asignatura:** Sistemas Operativos

## Qué hice

Desplegué mi gestor de tareas académicas en una máquina virtual con Ubuntu Server. El gestor permite consultar las tareas por materia. Al entrar como administrador, puedo crearlas, editarlas o eliminarlas. La aplicación usa Flask y SQLite. Gunicorn ejecuta Flask en el puerto interno 8000 y Nginx recibe las visitas del navegador por el puerto 80. Los comandos de administración los ejecuté en Ubuntu Server mediante una sesión SSH por el puerto 22.

## Cómo fue el despliegue

1. Instalé los programas y preparé el usuario `tareas` y las carpetas para el código, los datos y los respaldos.
2. Copié el proyecto por SCP, instalé las dependencias en un entorno virtual y probé la ruta `/api/health`.
3. Configuré el servicio con systemd y conecté Nginx con Gunicorn. Dejé habilitados los puertos 22 y 80 en el firewall.
4. Revisé los registros, hice un respaldo de SQLite y programé las copias diarias con cron.
5. Guardé una tarea de prueba, reinicié Ubuntu y comprobé que `tareas` y Nginx arrancaran automáticamente. Para verificar la persistencia se puede volver a abrir el gestor y buscar esa misma tarea.

Durante la práctica, Apache estaba usando el puerto 80. Lo detuve para que Nginx pudiera arrancar. Gunicorn también necesitaba una carpeta temporal escribible y lo resolví con `PrivateTmp=true` en el servicio.

## Evidencias del despliegue

### Servicio de la aplicación

El servicio `tareas` aparece en estado `active (running)` y la ruta `/api/health` devuelve `{"ok":true}`. En la prueba de reinicio automático, el PID cambió de `14609` a `14636` porque el servicio tenía configurado `Restart=always`.

![Servicio tareas activo y comprobación de la ruta de salud](capturas/01-servicio-tareas.png)

### Firewall de Ubuntu

UFW quedó activo. Las conexiones entrantes permitidas son las del puerto 22 para SSH y las del puerto 80 para el sitio web.

![Estado de UFW con los puertos 22 y 80 permitidos](capturas/02-firewall.png)

### Permisos de la carpeta de datos

Al ejecutar `ls -ld /var/lib/tareas` obtuve esta salida. El permiso `700` le da al dueño `tareas` permisos de lectura, escritura y acceso, y reserva esos permisos al dueño. La cuenta del servicio usa `nologin` porque Gunicorn la utiliza para ejecutarse y no requiere una sesión interactiva.

```text
drwx------ 2 tareas tareas 4096 Dec 10 15:31 /var/lib/tareas
```

### Copia de seguridad

El listado muestra dos copias de SQLite. También se ve la programación del respaldo diario a las 02:30 y que `cron` estaba activo.

![Respaldos de SQLite y respaldo diario configurado](capturas/03-respaldo-cron.png)

### Gestor de tareas desde el navegador

Abrí el gestor usando la IP de Ubuntu y guardé **Informe 1** en Sistemas Operativos antes de reiniciar la máquina virtual.

![Gestor abierto con la IP del servidor y la tarea Informe 1](capturas/04-gestor-navegador.png)

### Servicios después del reinicio

`uptime -s` muestra el arranque de Ubuntu. Los dos resultados `active` corresponden al gestor y a Nginx.

![Comprobación de ambos servicios activos después del reinicio](capturas/05-servicios-despues-reinicio.png)

## Cómo se juega

Descarga [tuxito_cyber_laberinto.html](tuxito_cyber_laberinto.html) y ábrelo en tu navegador con doble clic. Funciona sin internet.

- **Batallas:** elige el movimiento correcto para vencer a cada Glitch. Son cinco batallas y empiezas con cinco corazones. Usa las flechas y Enter, o toca una opción y pulsa **Usar movimiento**.
- **Laberinto:** en cada una de las cinco salas, mueve a Tuxito con las flechas o con los botones de pantalla. Para avanzar, entra por la puerta que tenga la respuesta correcta.
- **Ver guía:** abre las diez etapas de la práctica, con sus comandos y comprobaciones. El botón **Sonido** permite apagar o encender los efectos.

Preparé el HTML con ayuda de IA y usé las situaciones de mi despliegue para las preguntas del juego.
