# Semana 10: Servicios en Ubuntu Server (guía HTML con juegos)

**Estudiante:** Juan Alejandro Bravo Peñarreta
**Fecha:** 14/12/2026

## Qué se pidió

En la pizarra quedó la orden de que la IA genere un HTML con tres partes: **info necesaria**, **diagramas explicativos** y **juegos de evaluación**. El tema es el de las diapositivas de la semana, "Servicios en Ubuntu Server" (Tngo. Joaquín Pérez). Ese HTML se documenta en este `.md` y se sube con un PR.

**Archivo:** [servicios-ubuntu-server.html](servicios-ubuntu-server.html). Hay que descargarlo y abrirlo en el navegador. Es un solo archivo, no necesita internet ni instalar nada.

![Portada](imagenes10/portada.png)

## Qué tiene el HTML

La guía sigue el orden de las 17 diapositivas y usa los mismos ejemplos de clase: Ana, Luisa, Pedro, el grupo `soporte`, la base `aula` y la red `192.168.10.0`.

| Tema de las diapositivas | Info | Diagrama o parte interactiva |
|---|---|---|
| Servidor y cliente: el restaurante | Cliente que pide, servidor que atiende y los servicios web (Apache), datos (MariaDB) e IP (DHCP) | Botones que mandan una petición y muestran la respuesta animada |
| La terminal y las carpetas | El `$` no se escribe; `pwd`, `ls`, `cd`, `mkdir` | Un árbol de carpetas donde se entra con un clic y la terminal muestra la salida |
| sudo y herramientas | root tiene todas las llaves, la contraseña no muestra asteriscos, `Permission denied`; `apt`, `systemctl`, `nano` | |
| Red: la dirección de una casa | IP = número de casa, máscara = tamaño del barrio, gateway = puerta, DNS = agenda; IP fija (local comercial) o automática (hotel) | Dibujo del barrio 192.168.10.0/24: cada parte se explica al tocarla |
| Usuarios y grupos | `adduser`, `groupadd`, `usermod -aG`, `groups` | El grupo soporte dibujado, y la prueba de qué pasa con y sin `-a` |
| Permisos rwx | Cómo leer `-rwxrwx--- ana soporte` | 9 interruptores rwx y una tabla que dice qué pueden hacer Ana, Luisa y Pedro, con el número para `chmod` |
| MariaDB | El archivador digital: instalar, entrar, `CREATE DATABASE`, `CREATE USER`, `GRANT`, `FLUSH PRIVILEGES` | Paso a paso de la clase, con lo que se va creando |
| DHCP | El recepcionista del hotel y los dos archivos de configuración | PCs que se conectan y reciben .101, .102…; cada línea de la configuración se explica al tocarla |
| Mini glosario | IP, DHCP, DNS, sudo, rwx, Apache, MariaDB… | Tarjetas que se voltean |

![Cliente y servidor](imagenes10/cliente.png)

![Permisos rwx](imagenes10/permisos.png)

![DHCP](imagenes10/dhcp.png)

## Los juegos de evaluación

Al terminar los tres juegos se muestra la nota sobre 10 (26 puntos en total) y un rango.

1. **Misiones en la terminal (10 misiones):** se escribe el comando de verdad: averiguar dónde estás, crear una carpeta, instalar Apache, revisar su estado, crear a Pedro y el grupo soporte, agregar a Luisa con `-aG`, entrar a MariaDB y crear la base `aula`. La terminal responde como la real: si falta `sudo` sale `Permission denied`, si falta el `;` en SQL se queda en `->` y si se usa `-G` sin `-a` avisa que Luisa perdería sus grupos.
2. **¿Quién puede? (8 rondas):** aparece un `ls -l` con permisos al azar y hay que decidir si Ana, Luisa o Pedro pueden leer, escribir o entrar.
3. **Analogías y conceptos (8 preguntas):** salen al azar de un banco de 18 preguntas sobre el restaurante, el hotel, el barrio, el archivador y los comandos clave.

![Juego de la terminal](imagenes10/juego-terminal.png)

![Juego de permisos](imagenes10/juego-permisos.png)

## Cómo lo hice

Le pasé a la IA las diapositivas de la semana y la foto de la pizarra, y le pedí un solo HTML, sin librerías externas, con las tres partes que pidió el profe y con los ejemplos de la clase. Después lo probé en el navegador del computador y en tamaño de celular. Jugué los tres juegos completos y me equivoqué a propósito (sin `sudo`, sin `;`, sin `-a`) para comprobar que la terminal respondiera bien.

![Nota final](imagenes10/nota.png)

## Lo que me llevo

Lo que más me ayudó fueron las comparaciones de la clase: el servidor es la cocina, el DHCP es el recepcionista del hotel y la base de datos es un archivador. Con eso cada servicio tiene un trabajo claro. En la práctica me quedan tres detalles que causan la mayoría de errores: poner `sudo` solo cuando hace falta, no olvidar la `-a` en `usermod -aG` y terminar cada instrucción SQL con `;`. También aprendí a leer los permisos por tríos (dueño, grupo y otros) en lugar de intentar leer los 10 caracteres de una vez.
