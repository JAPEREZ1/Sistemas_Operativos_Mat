# Semana 10: Guía HTML sobre la dirección IP y la máscara de subred

**Estudiante:** Juan Alejandro Bravo Peñarreta
**Fecha:** 14/12/2026

## Qué se pidió

En la pizarra quedó el ejemplo `192.168.10.0 /24` con su máscara `255.255.255.0`, y la orden de que la IA genere un HTML con tres partes: **info necesaria**, **diagramas explicativos** y **juegos de evaluación**. Ese HTML se documenta en este `.md` y se sube con un PR.

**Archivo:** [ip-mascara-subred.html](ip-mascara-subred.html). Hay que descargarlo y abrirlo en el navegador. Es un solo archivo, no necesita internet ni instalar nada.

![Portada](imagenes10/portada.png)

## Qué tiene el HTML

| Parte de la pizarra | Sección | Qué explica |
|---|---|---|
| Info necesaria | 1. Lo que hay que saber | Qué es una IP (32 bits, 4 octetos de 0 a 255), parte de red y parte de host, máscara de subred, notación CIDR, dirección de red, broadcast, gateway, la fórmula `2^(32 − CIDR) − 2`, tabla de máscaras (/8 a /30) e IPs privadas y especiales |
| Diagramas explicativos | 2. Los 32 bits | Un control para cambiar el prefijo de /8 a /30; los bits de red se pintan de azul y los de host de naranja, y se actualizan la máscara y la cantidad de equipos |
| | 3. La operación AND | Escribes una IP y se ve en binario cómo la máscara deja solo la parte de red |
| | 4. Diagrama de red | La red 192.168.10.0/24 con router, switch, PCs, un Ubuntu Server y el broadcast, más una segunda red 192.168.20.0/24. Al tocar cada equipo sale su explicación, y hay un paquete animado que muestra por qué hay que pasar por el gateway |
| | 5. Dividir una red | Cómo una /24 se parte en 2, 4, 8 o 16 subredes y qué es el "salto" |
| Relación con el SO | 6. En Ubuntu Server | `ip a`, `ip route`, IP fija con netplan, `netplan try`, `ping` y el error típico del gateway fuera de la red |
| | 7. Calculadora | Pones `IP/prefijo` y te da máscara, red, broadcast, rango de equipos, si es privada y el binario |
| Juegos de evaluación | 8. Evaluación | Tres juegos con nota sobre 10 |

![La operación AND](imagenes10/and.png)

![Diagrama de las dos redes](imagenes10/diagrama-red.png)

## Los juegos de evaluación

Las preguntas se generan al azar, así que cada partida es distinta. Al fallar siempre se explica la respuesta correcta.

1. **Interruptores binarios (5 rondas):** hay 8 interruptores que valen 128, 64, 32… 1 y hay que encender los justos para formar un número, por ejemplo 192 o 255. Sirve para perderle el miedo al binario.
2. **¿Están en la misma red? (8 rondas):** aparecen dos IPs con su máscara y hay que decidir si se hablan directo o si necesitan el router.
3. **El subneteador (8 preguntas):** preguntas tipo examen sobre la máscara de un /26, el CIDR de una máscara, la cantidad de equipos, la dirección de red, el broadcast y qué IP es válida para un equipo.

Al terminar los tres sale la nota (aciertos sobre 21, llevado a 10) con un rango, desde "A repasar" hasta "Administrador de red".

![Juego 3 en una partida](imagenes10/juegos.png)

## Cómo lo hice

Le pasé a la IA la foto de la pizarra y le pedí un solo HTML, sin librerías externas, con las tres partes que pidió el profe y con el mismo ejemplo de la clase (192.168.10.0/24). Después lo probé en el navegador del computador y en tamaño de celular: jugué los tres juegos completos fallando a propósito algunas preguntas para ver las explicaciones, y comprobé varios resultados de la calculadora a mano.

## Lo que me llevo

Lo que más me sirvió fue ver la máscara como una regla que separa la "calle" (red) del "número de casa" (host). Con eso se entiende todo lo demás: dos equipos están en la misma red si al aplicarles la máscara les sale la misma dirección de red, la primera dirección es la red y la última el broadcast, y en una /24 quedan 254 equipos. También me quedó el truco del salto (256 menos el último octeto de la máscara) para sacar rápido las subredes de una /26 o /27, y que en Ubuntu todo eso se ve con `ip a` y `ip route`.
