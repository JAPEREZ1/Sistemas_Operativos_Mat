# KERNEL PANIC: Duelo de Procesos

Plan de la tarea de Sistemas Operativos (escape room en Ubuntu Server).
Juego de peleas por turnos simultáneos, en 3D con Three.js y modelos hechos con Sculta.

---

## 1. Análisis de la tarea

Lo que **pide** la tarea y lo que **se evalúa**:

| Área | Peso | Qué implica para nuestro juego |
|---|---|---|
| Juego funcional | 20 | 5 salas en orden, respuestas validadas en el servidor, pistas que restan puntos, puntaje |
| Persistencia | 15 | SQLite en `/var/lib/...`, el avance sobrevive a recargar y a `reboot` |
| Panel admin | 15 | `/admin` con clave, ranking, CSV, borrar partidas |
| IP fija + acceso | 10 | `http://IP` sin puerto, desde otro equipo |
| systemd | 15 | Usuario sin privilegios, arranque automático, `Restart=always` |
| Nginx + firewall | 10 | Proxy inverso, `ufw` solo SSH y HTTP |
| Seguridad | 5 | Clave en `/etc/.../env` con `chmod 600`, nada en el código |
| Documentación | 10 | Comandos en orden + capturas de `systemctl status` y `ufw status`, en PR |

**Observación clave:** el 55 % de la nota es despliegue. El juego puede ser creativo, pero tiene que cumplir
las reglas del enunciado: **partida individual (RF02)**, **mínimo 5 salas (RF03)**, **validación en servidor (RF04)**.

**Cómo encaja una pelea con esas reglas**

- Cada jugador pelea solo contra **5 jefes** (las 5 salas). Se compite entre compañeros en la **tabla de clasificación**.
- La "pelea simultánea" es entre el jugador y el jefe. El jefe lo decide el servidor, así que el navegador no puede hacer trampa.
- Los 10 jugadores simultáneos solo comparten ranking, no partida. Eso baja el riesgo técnico.

---

## 2. Concepto

**Eres el usuario azul de gel de un escritorio antiguo que se corrompió.** Cinco procesos corruptos bloquean el camino al
`root`. Los derrotas combinando **intuición** (adivinar qué hará el jefe) y **conocimiento de SO**
(responder bien para potenciar el golpe). Cada jefe suelta una letra; las cinco forman la contraseña final: **CHMOD**.

### Los 5 jefes (las 5 salas)

| # | Jefe | Tema SO | Comportamiento en combate | Reto de conocimiento | Letra |
|---|---|---|---|---|---|
| 1 | **Zombi** | Procesos | Lento, ataca en rachas, se "revive" una vez | Tabla `ps`: ¿cuál es el padre del zombi? | C |
| 2 | **Hidra Round Robin** | Planificación | Cambia de ataque cada turno (quantum) | Calcular orden de finalización con RR o SJF | H |
| 3 | **Fuga de Memoria** | Memoria | Se hace más grande cada turno si no lo golpeas | Traducir dirección lógica a física (paginación) | M |
| 4 | **Gemelos Deadlock** | Interbloqueos | Dos cuerpos: uno protege al otro | Hallar secuencia segura (banquero) | O |
| 5 | **Kernel Panic (jefe final)** | Archivos y permisos | Imita tu último movimiento | `rwx` a octal, ¿qué grupo accede? | D |

Los números de cada reto se **generan en el servidor** (PIDs, quantums, direcciones). Cada compañero recibe
valores distintos y no se pueden copiar la respuesta.

---

## 3. Mecánica de combate

### Turnos simultáneos, decisión libre

Cada ronda dura **6 segundos**. Los dos eligen a la vez, en secreto, y se revela todo junto.
Puedes cambiar tu elección hasta que acabe el tiempo (decisión libre, no por orden).

**Triángulo de movimientos** (con pagos distintos, para que no sea piedra-papel-tijera aburrido):

| Movimiento | Vence a | Daño si gana | Extra |
|---|---|---|---|
| **GOLPE** (rápido) | RUPTURA | 12 | Suma combo |
| **RUPTURA** (pesado) | ESCUDO | 22 | Rompe la guardia, deja al rival aturdido |
| **ESCUDO** (`chmod 000`) | GOLPE | 16 de contraataque | +1 de energía |

Empate = choque: 4 de daño a cada uno.

### Overclock (la parte educativa)

Una vez por ronda, antes de que acabe el tiempo, puedes responder una **mini-pregunta de SO** (3 opciones, 5 s):

- Correcta: tu movimiento hace **×1.5** y gana los empates.
- Incorrecta: pierdes el turno de potenciar y recibes 5 de daño.
- **Pista** (RF05): muestra la "intención" del jefe, pero resta 15 puntos.

### Energía y `sudo`

Con 3 de energía puedes lanzar `sudo`: golpe de 30 que ningún escudo detiene. Se carga con escudos exitosos
y con respuestas correctas. Da un momento de clímax en cada pelea.

### Lectura del jefe (el "yomi")

Cada jefe tiene un **tell**: una animación o texto de terminal antes de decidir (`> fork()...`, `> malloc(9999)`).
Aprender el patrón de cada jefe es la parte de pensar. El servidor guarda el movimiento del jefe antes de que
juegues y solo lo revela al resolver la ronda.

### Duración

~60-90 s por jefe, ~6-8 min la partida completa. Tiempo límite global configurable con `DURACION_MIN` (por defecto 10).

---

## 4. Puntaje y clasificación

```text
Por jefe:  100 base
         + HP restante x 2
         + bonus de rapidez (hasta 50)
         + combo máximo x 5
         - 15 por pista
```

Ordena por puntaje y, en empate, por menor tiempo. La tabla se muestra en vivo al terminar y en `/admin`.
Se guarda por partida: apodo, puntaje, tiempo, errores, pistas, jefe alcanzado.

**Extra opcional (solo si sobra tiempo):** *Revancha fantasma*. Pelear contra una grabación de los movimientos del
jugador #1 del ranking. Es barato, porque el servidor ya guarda cada movimiento.

---

## 5. Arquitectura técnica

```text
Navegador (Three.js, modelos .glb de Sculta)
        │  fetch/JSON
        ▼
Nginx :80  ──►  Gunicorn 127.0.0.1:8000 (Flask)  ──►  SQLite /var/lib/kernelpanic/juego.db
```

| Capa | Decisión | Por qué |
|---|---|---|
| Backend | **Node.js sin dependencias** (`http` + `node:sqlite`) | **Cambio respecto al plan inicial:** en tu PC no hay Python, y la guía (B7) admite Node. En el servidor hará falta Node 22.5 o superior |
| Base de datos | **SQLite** en modo WAL | Suficiente para 10 jugadores, sobrevive al reinicio |
| Comunicación | **HTTP/JSON** por ronda (sin WebSockets) | Partida individual: no hace falta tiempo real. Menos cosas que fallan |
| Estado | Todo en el servidor (jefe, HP, ronda, respuestas) | Cumple RF04 y RF06: recargar continúa |
| Frontend | **Three.js local** (`three.module.js` copiado al proyecto) | RNF01: sin internet en el servidor, nada de CDN |
| Modelos | **Sculta → `.glb`**, generados en mi PC | El servidor solo sirve archivos estáticos, no necesita Sculta |
| Audio | WebAudio sintetizado | Sin archivos pesados ni licencias |
| Admin | `/admin` con cabecera de clave, `CLAVE_ADMIN` desde entorno | RF08, RF09, RNF05 |

### API (resumen)

| Ruta | Acción |
|---|---|
| `POST /api/entrar` | Crea partida con apodo único |
| `GET /api/estado` | Devuelve jefe actual, HP, ronda, tiempo restante (para recargar) |
| `POST /api/jugar` | Envía movimiento (+ respuesta de overclock); el servidor resuelve y devuelve resultado |
| `POST /api/pista` | Pista de la ronda, resta puntos |
| `POST /api/final` | Valida la contraseña `CHMOD` |
| `GET /api/ranking` | Top 10 |
| `GET /admin`, `/admin/csv`, `POST /admin/borrar` | Panel protegido |

### Tablas

`jugadores(id, apodo UNIQUE, token, inicio, fin, puntaje, estado)` ·
`jefes_estado(jugador_id, jefe, hp_jugador, hp_jefe, energia, ronda, mov_jefe_oculto, semilla)` ·
`jugadas(jugador_id, jefe, ronda, mov, mov_jefe, danio, correcta, pista)`

---

## 6. Los modelos 3D con Sculta

Sculta crea sólidos cerrados a partir de primitivas (`box`, `sphere`, `cyl`, `revolve`, `loft`, `text3d`, booleanos)
y exporta `.glb` con materiales y emisivo. Estilo: **Windows XP soñado + PlayStation 2** (ver sección 6.1).

| Modelo | Cómo se construye | Animación en Three.js |
|---|---|---|
| Jugador (robot-proceso) | Torso `box` biselado, cabeza `sphere`, brazos `cyl`, visor emisivo | Partes separadas: ataque, escudo, golpe recibido |
| Zombi | `box` irregulares, ojos `X`, cables `tube` | Se arrastra, tiembla al revivir |
| Hidra RR | 3 cabezas `cone` sobre `torus` | Cada cabeza rota al cambiar de quantum |
| Fuga de memoria | `sphere` que crece, `shell` translúcido (`alpha`) | Escala según los turnos |
| Gemelos Deadlock | Dos `gear` entrelazados | Giran trabados |
| Kernel Panic | `text3d("ERROR")` + `torus` + núcleo emisivo | Imita tu pose |
| Escenario | Placas de circuito, `pipe` y chips (`box`), pilares emisivos | Pulso de luz |

Flujo: escribir `.sculta` → `eval --scene --out modelo.glb --render vista.png` → revisar la vista previa →
copiar a `static/modelos/`. Cada modelo se exporta con partes con nombre para animarlas por separado.

Efectos Three.js: bloom suave, sacudida de cámara, partículas de chispas, números de daño flotantes,
barra de energía. Pixel ratio limitado a 2 para que vaya bien en celulares (RNF03).

### 6.1 Dirección de arte: XP onírico + PS2

Referencia: el avatar azul de cristal tipo mensajería de XP (adjunto). Ese brillo de gel será la firma visual del juego.

| Elemento | Cómo se ve | Cómo se logra |
|---|---|---|
| **Jugador** | Figura azul de gel brillante, como el icono de la imagen | Sculta: `sphere` (cabeza) + `revolve` (torso), `mat` azul con `roughness` bajo, `transmission` y `emissive` cian abajo |
| **Escenario** | Colina verde y cielo azul con nubes (estilo "Bliss"), flotando en un vacío suave | Plano con textura generada en canvas, degradado de cielo, fog pastel |
| **Jefes** | Cosas de XP corruptas: ventanas de error, disquetes, relojes de arena, carpetas, CD rayados | Sculta con cajas y toros; materiales opacos y un toque de glitch |
| **Interfaz** | Ventanas Luna: barra de título azul, bordes redondeados, botones verdes tipo "Inicio" | HTML/CSS; el menú y el ranking son "ventanas" con botón cerrar |
| **Look PS2** | Pocos polígonos, texturas pequeñas, sombreado suave, vibración leve de vértices, bordes dentados | Render a baja resolución (~480x360) escalado con `image-rendering: pixelated`, `flatShading` en jefes, texturas de 64-128 px con `NearestFilter`, dithering en un paso final |
| **Ambiente "soñado"** | Brillo suave, polvo flotando, luz cálida, calma | Bloom ligero, partículas lentas, música ambiental sintetizada (acordes suaves) |
| **Menú** | Estilo pantalla de inicio de PS2: torres de luz azul y partículas, texto flotando | Escena Three.js con columnas translúcidas animadas |

**Decisión de coherencia:** la historia pasa a ser "el escritorio de un sistema antiguo se corrompió". Los 5 jefes son
errores del sistema y el jugador es el usuario azul de gel que lo repara. El tema de SO se mantiene intacto.

**Equilibrio:** el render pixelado también ayuda al rendimiento en celulares. Se deja un interruptor "Nítido / Retro" por si alguien lo ve muy borroso.

---

## 7. Fases de trabajo

Orden pensado para que **lo que más puntúa quede listo primero** (despliegue) y lo vistoso después.

| Fase | Trabajo | Resultado comprobable |
|---|---|---|
| **0. Base** | Carpeta del proyecto, Flask mínimo, copiar Three.js local | Página en blanco que sirve en `localhost:8000` |
| **1. Backend** | Tablas, `/api/*`, motor de combate, bancos de preguntas con números aleatorios, `/admin` | Jugar una partida completa con `curl` |
| **2. Despliegue temprano** | Pasos B1-B10 en la VM con una versión simple | `http://IP` abre desde otro equipo y sobrevive a `reboot` |
| **3. Modelos Sculta** | Jugador, 5 jefes, escenario; vistas previas | 7 `.glb` revisados |
| **4. Cliente 3D** | Escena, cámara, UI de combate, overclock, animaciones, audio | Pelear de principio a fin en el navegador |
| **5. Balance** | Probar duración, daños, dificultad de preguntas | Partida de 6-8 min |
| **6. Entrega** | Re-despliegue, capturas `systemctl status` y `ufw status`, doc de comandos, PR | Lista de verificación B10 completa |

Despliegue en la fase 2 y no al final: si la VM da problemas de red, se descubre con tiempo.

---

## 8. Estructura de carpetas

```text
KernelPanic/
├── app.py                 # Flask: rutas y reglas
├── combate.py             # Resolución de rondas y jefes
├── retos.py               # Generadores de preguntas por tema
├── requirements.txt       # flask, gunicorn
├── static/
│   ├── index.html
│   ├── juego.js           # Three.js + UI
│   ├── vendor/three/      # three.module.js, GLTFLoader (local)
│   └── modelos/*.glb      # Salida de Sculta
├── modelos3d/*.sculta     # Fuentes de los modelos
└── despliegue/            # DESPLIEGUE.md, mijuego.service, nginx.conf
```

---

## 9. Mapa de requisitos

| Requisito | Dónde se cumple |
|---|---|
| RF01 apodo único | `/api/entrar`, `UNIQUE` en BD |
| RF02 individual + tiempo | Partida por jugador, `DURACION_MIN` |
| RF03 5 salas en orden | 5 jefes; el servidor no deja saltarse |
| RF04 validación servidor | Jefe oculto + respuestas resueltas en `app.py` |
| RF05 pista que resta | `/api/pista`, -15 |
| RF06 recarga | `/api/estado` reconstruye la pelea |
| RF07 datos en BD | `jugadas` guarda todo |
| RF08/09 admin | `/admin`, CSV, borrar |
| RNF02 10 jugadores | gunicorn 2 workers x 4 hilos + SQLite WAL |
| RNF03 celular | Controles táctiles, pixel ratio limitado |
| RNF05 / RD08 | `CLAVE_ADMIN` y `SECRET_KEY` en `/etc/kernelpanic.env` (600) |
| RD05-RD09 | Pasos B4-B10 de la guía, sin cambios |

---

## 10. Riesgos

| Riesgo | Mitigación |
|---|---|
| VM en modo NAT, nadie entra | Adaptador en **puente** desde el principio |
| Wi-Fi del curso aísla clientes | Probar pronto con un celular; plan B: otro router |
| Celulares viejos van lentos con 3D | Low-poly, sin sombras dinámicas, bloom desactivable |
| Preguntas muy difíciles, juego frustrante | Pista disponible y balance en fase 5 |
| Tentación de añadir demasiado | **Fuera de alcance:** PvP en vivo, cuentas, WebSockets |

---

## 11. Referencias

- [Designing Yomi (Sirlin)](https://www.sirlin.net/articles/designing-yomi): por qué los pagos distintos hacen interesante el piedra-papel-tijera.
- [Yomi en Game Informer](https://gameinformer.com/b/features/archive/2011/09/05/if-you-like-fighting-games-you-ll-love-yomi.aspx): peleas con selección simultánea.
- [Fantasy Strike](https://en.wikipedia.org/wiki/Fantasy_Strike): peleas accesibles y el "Yomi Counter" como respuesta a la predicción.
- [Marvel Snap y los turnos simultáneos](https://www.gamedeveloper.com/game-platforms/designers-don-t-sleep-on-marvel-snap-s-simultaneous-turns): lectura del rival en turnos simultáneos.
- [OpenSphinx](https://neofuzz.github.io/OpenSphinx) y [omi multiplayer](https://github.com/MythKid/omi-multiplayer): ejemplos de Three.js con servidor y de ranking en SQLite.


> **Actualización:** el diseño final cambió a 3 minijuegos (Mata procesos, Quiz-pelea y Duelo táctico) en 5 salas. Ver PROBAR.md; la mecánica G/R/E de arriba ya no se usa.


> **Actualización 2:** quedó solo el Quiz-pelea con preguntas de comandos de Linux de nivel creciente (ver PROBAR.md).
