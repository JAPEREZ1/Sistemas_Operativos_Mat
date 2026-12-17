# Tuxito: Escape de Isla Ubuntu

**Estudiante:** Luis Anthony Illescas Montalván  
**Asignatura:** Sistemas Operativos  
**Docente:** Joaquín Pérez

Creé un escape room con el estilo de Tuxito. El jugador entra con un apodo y recorre cinco salas en orden antes de que termine el tiempo. Esta versión usa Flask y SQLite: las respuestas se comprueban en el servidor y la partida se guarda allí.

## Las cinco salas

| Sala | Reto |
|---|---|
| Bosque de permisos | Formar los permisos de un cofre usando lectura, escritura y ejecución. |
| Fantasma de los procesos | Encontrar al padre de un proceso zombi en una tabla. |
| Puente de la red | Elegir una IP disponible dentro del rango indicado. |
| Torre de los servicios | Formar un comando de systemctl. |
| Núcleo de memoria | Traducir una dirección con una tabla de páginas y marcos. |

Hay un mapa para caminar con flechas o WASD. También se puede tocar la sala disponible, lo que facilita jugar desde el celular. El botón de sonido activa efectos locales; no se descargan imágenes, fuentes o sonidos de Internet.

## Partidas y puntaje

- Se empieza con 1000 puntos y, por defecto, 40 minutos.
- Cada error descuenta 10 puntos. Cada pista descuenta 25, una sola vez por sala.
- El servidor conserva apodo, sala, errores, pistas, puntaje, inicio y vencimiento.
- Recargar conserva la partida. El reloj sigue corriendo aunque se cierre la página.
- Solo se envía al navegador el reto actual, sin su respuesta correcta. Las respuestas están en `challenges.py`, que Flask no publica como archivo web.
- El apodo es único, también si se cambia entre mayúsculas y minúsculas. Se usa el mismo navegador para retomar la sesión.

## Panel del profesor

Se abre en `/admin` con la clave definida fuera del código. Muestra ranking, salas, errores, pistas, puntaje y tiempo. Permite descargar CSV y borrar una partida o todas, escribiendo BORRAR. La sesión de administrador dura 30 minutos.

Las sesiones están firmadas; las operaciones de escritura verifican un token CSRF. SQLite usa WAL, espera por los bloqueos y actualiza cada intento en una transacción. La aplicación de producción se ejecuta con Gunicorn, dos procesos y cuatro hilos por proceso.

## Estado comprobado

El juego se probó localmente con una partida completa de cinco salas y recarga entre salas. Las ocho pruebas automatizadas pasaron, incluyendo diez jugadores concurrentes, vencimiento del reloj, bloqueo de saltos, pistas, persistencia, ranking, CSV y borrado administrativo.

El despliegue y sus evidencias deben comprobarse en el Ubuntu Server del estudiante. No se presentan pruebas locales como capturas de systemd o UFW.

## Ejecutar las pruebas

```bash
python3 -m venv venv
./venv/bin/pip install -r requirements.txt
./venv/bin/python -m unittest discover -s tests -v
```

Las pruebas generan claves aleatorias y bases temporales. No utilizan partidas reales ni incluyen claves de producción.

## Desplegar

Sigue [DESPLIEGUE.md](DESPLIEGUE.md). El instalador es `deploy/deploy.sh` y el recolector de comprobaciones es `deploy/evidence.sh`. El archivo `env.example` solo enumera la configuración necesaria: no contiene contraseñas.

El juego necesita el servidor; abrir `templates/index.html` con doble clic no ejecuta Flask ni la base de datos.

## Relación con el enunciado

| Requisitos | Implementación |
|---|---|
| RF01–RF03 | Apodo único, reloj configurable y cinco salas consecutivas. |
| RF04–RF07 | Validación privada, pistas, recuperación al recargar y eventos en SQLite. |
| RF08–RF09 | Panel con clave, ranking, CSV y borrado. |
| RNF01–RNF03 | Recursos locales, prueba de diez jugadores y diseño adaptable. |
| RNF04–RNF05 | Unidad systemd y configuración privada de entorno. |
| RD01–RD09 | Preparación y comprobaciones de Ubuntu, IP, Nginx, UFW y reinicio en la guía de despliegue. |

Desarrollado con apoyo de IA a partir del personaje Tuxito anterior. Referencias técnicas: [Flask](https://flask.palletsprojects.com/en/stable/), [SQLite WAL](https://www.sqlite.org/wal.html) y el enunciado del docente.
