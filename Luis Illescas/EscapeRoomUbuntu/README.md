# Tuxito: Escape de Isla Ubuntu

**Estudiante:** Luis Anthony Illescas Montalván  
**Asignatura:** Sistemas Operativos  
**Docente:** Joaquín Pérez

Creé un escape room con el estilo de Tuxito. El jugador entra con un apodo y recorre cinco salas en orden antes de que termine el tiempo. Esta versión usa Flask y SQLite: las respuestas se comprueban en el servidor y la partida se guarda allí.

## Las cinco salas

| Sala | Reto |
|---|---|
| CPU Express | Armar un tren de trabajos siguiendo SJF: primero los más cortos. |
| Cablemanía | Unir con cables el navegador, Nginx, Gunicorn, Flask y SQLite. |
| Aduana de paquetes | Llevar cada puerto a la zona pública o interna. |
| Ruta del respaldo | Girar tuberías para llevar la copia a otro disco. |
| Rompe el bloqueo | Liberar y repartir recursos para terminar dos procesos. |

Hay un mapa para caminar con flechas o WASD. También se puede tocar la sala disponible, lo que facilita jugar desde el celular. El botón de sonido activa efectos locales; no se descargan imágenes, fuentes o sonidos de Internet.

Los cinco juegos reemplazan los retos anteriores. Se juega tocando piezas, conectando, clasificando y girando: no hay que escribir respuestas. En el último reto Flask reproduce los movimientos y rechaza tomar recursos ocupados o ejecutar procesos sin los dos recursos necesarios.

La versión nueva pasó diez pruebas locales y las mismas diez dentro de Ubuntu Server, incluyendo diez jugadores simultáneos. Completé las cinco salas desde el navegador local con 1000 puntos, cero errores y cero pistas, y revisé el primer tablero a 390 píxeles de ancho. Después desplegué los juegos nuevos en Ubuntu, abrí el tren CPU desde Windows y comprobé que una sala superada y 1000 puntos se conservaban al recargar.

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

El juego está desplegado en Ubuntu Server con Gunicorn en `127.0.0.1:8010`, Nginx en el puerto 80 y `tuxito-escape` activo y habilitado. UFW permite SSH y HTTP. Pasaron diez pruebas locales y las mismas diez en Ubuntu, incluida la simulación de diez jugadores concurrentes.

**Acceso comprobado el 22 de diciembre: http://192.168.100.242/**. Abrí el juego desde Chrome en Windows con el adaptador 1 de VirtualBox en modo puente. La dirección fue asignada por DHCP en la red de esa prueba. Para abrir el juego se usa HTTP y la dirección IPv4 del servidor.

En la prueba del 18 de diciembre también configuré una red privada entre Windows y Ubuntu: la segunda tarjeta, solo anfitrión, utiliza `192.168.56.10/24` en `enp0s8` y Windows utiliza `192.168.56.1`. El DHCP de VirtualBox reparte de `.101` a `.254`; `.10` queda fuera de ese rango. La comprobación ARP no detectó otro equipo utilizando esa dirección. Netplan validó el archivo y confirmé `netplan try` después de abrir el juego.

El adaptador puente conecta Ubuntu con la red de la laptop. Para consultar su dirección se ejecuta `ip -4 -br addr show enp0s3` y se abre `http://IP` sin el prefijo `/24`. Los dispositivos que accedan por Wi-Fi deben estar en la misma red y tener comunicación entre sí. La dirección `192.168.56.10` corresponde únicamente a la red privada de VirtualBox.

El 18 de diciembre corregí un atraso de unos 12 minutos en el reloj de Ubuntu, guardé la hora en el RTC y reinicié Ubuntu otra vez. Sin entrar a la consola ni iniciar manualmente la aplicación, recargué http://192.168.56.10/ en el mismo navegador. La partida RelojFinalLuis conservó CPU Express completada, 1000 puntos y el reloj en marcha (37:30). Quedó comprobado el arranque automático con la IP fija y la recuperación de la sesión después de este reinicio.

Las [capturas reales](evidencias/README.md) conservan las fechas, direcciones y resultados de las pruebas del despliegue.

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
