# Explicación de las cinco salas

Las salas se definen en `ESCAPE-OS/services/rooms.py`. Sus respuestas, pistas y validadores se quedan en el servidor: el cliente solo recibe la historia, la misión, la pista visual, el widget y los datos públicos de entrada.

Cada sala se resuelve en orden. La puntuación de la sala es `puntos base − penalización de la pista` si el jugador usó la pista; en caso contrario se otorgan los puntos base.

| Sala | Título | Tema | Base | Pista | Penalización |
|---|---|---|---|---|---|
| 1 | El proceso perdido | Procesos de Linux | 100 | 25 | 25 |
| 2 | La memoria oculta | Administración de memoria | 120 | 30 | 30 |
| 3 | El bloqueo del sistema | Interbloqueos | 140 | 35 | 35 |
| 4 | Los permisos secretos | Permisos de archivos Linux | 110 | 30 | 30 |
| 5 | El núcleo del sistema | Servicios de Linux | 130 | 35 | 35 |

**Puntuación máxima:** 600 puntos.

---

## Sala 1. El proceso perdido

- **Historia:** un proceso desconocido consume casi toda la CPU y bloquea el mecanismo de salida.
- **Misión:** escribir el comando que termina de forma inmediata al proceso intruso usando su PID.
- **Pista visual:** salida de `ps -eo pid,user,pcpu,stat,comm` con los procesos `systemd`, `sshd`, `bash`, `loop.sh` (PID 812, 99,7 % de CPU) y `sleep 300`.
- **Actividad:** fichas de comando (`kill`, `-9`, `-15`, `-SIGKILL`, `812`, `813`, `412`, `ps`, `top`, `pkill`, `killall`, `loop.sh`).
- **Pista opcional:** identifica el proceso 812 (`loop.sh`) y recuerda que `SIGKILL` se escribe `-9`.
- **Respuesta de referencia:** `kill -9 812`.
- **Validación:** se normalizan mayúsculas y espacios. Se aceptan variantes como `kill -SIGKILL 812`, `kill -s 9 812`, `kill -s SIGKILL 812`, `pkill -9 loop.sh`, `killall -9 loop.sh` y un punto y coma final. Se rechazan `kill 812` (sin señal), `kill -15 812` (señal que sí puede ignorarse), PIDs incorrectos y comandos encadenados.

## Sala 2. La memoria oculta

- **Historia:** la compuerta exige una dirección física exacta. La memoria usa paginación con páginas de 256 bytes.
- **Misión:** calcular la dirección física de la dirección lógica 1300 y escribir solo el número.
- **Pista visual:** tabla de páginas con ocho entradas; la página 5 apunta al marco 3. Se muestran los pasos del cálculo.
- **Actividad:** no tiene widget; el campo es numérico.
- **Pista opcional:** página = 1300 ÷ 256 = 5; desplazamiento = 1300 − (5 × 256) = 20; dirección física = (3 × 256) + 20.
- **Respuesta de referencia:** `788`.
- **Validación:** acepta el número con espacios o unidad opcional (`788 bytes`, `788 B`, `0788`). Rechaza otros números, decimales, negativos y texto.

## Sala 3. El bloqueo del sistema

- **Historia:** cinco procesos compiten por tres recursos y el sistema está al borde del interbloqueo.
- **Misión:** entregar una secuencia segura completa con los cinco procesos aplicando el algoritmo del banquero.
- **Pista visual:** estado con `Available = (3, 3, 2)`, recursos A, B y C, y la tabla de Allocation, Max y Need de P0 a P4:

| Proceso | Allocation | Max | Need |
|---|---|---|---|
| P0 | (0, 1, 0) | (7, 5, 3) | (7, 4, 3) |
| P1 | (2, 0, 0) | (3, 2, 2) | (1, 2, 2) |
| P2 | (3, 0, 2) | (9, 0, 2) | (6, 0, 0) |
| P3 | (2, 1, 1) | (2, 2, 2) | (0, 1, 1) |
| P4 | (0, 0, 2) | (4, 3, 3) | (4, 3, 1) |

- **Actividad:** fichas de secuencia con P0 a P4.
- **Pista opcional:** explica cómo elegir un proceso con `Need ≤ Available`, liberar su Allocation y continuar.
- **Respuesta de referencia:** `P1, P3, P4, P2, P0` (también son válidas, por ejemplo, `P1, P3, P0, P2, P4` y `P1, P3, P0, P4, P2`).
- **Validación:** el servidor simula el algoritmo del banquero. Acepta cualquier permutación completa de los cinco procesos que sea segura. Rechaza secuencias incompletas, repetidas, con procesos inexistentes o que en algún paso pidan más de lo disponible.

## Sala 4. Los permisos secretos

- **Historia:** el script que abre la última puerta tiene permisos estrictos: propietario lectura, escritura y ejecución; grupo lectura y ejecución; otros sin acceso.
- **Misión:** ajustar los permisos de `backup.sh` a `-rwxr-x---` y escribir su valor octal de tres dígitos.
- **Pista visual:** salida de `ls -l /srv/escape/backup.sh` con la cadena `-rwxr-x---`.
- **Actividad:** panel interactivo con nueve interruptores (tres permisos para propietario, grupo y otros) y vista previa simbólica.
- **Pista opcional:** r = 4, w = 2, x = 1; propietario 7, grupo 5, otros 0.
- **Respuesta de referencia:** `750` (también `0750` y `7 5 0`).
- **Validación:** normaliza espacios y acepta `750` con prefijo cero opcional. Rechaza `755`, `775`, cadenas simbólicas y valores fuera del rango octal.

## Sala 5. El núcleo del sistema

- **Historia:** la compuerta depende del servicio `escape-gate`, que está detenido y deshabilitado.
- **Misión:** escribir el comando de `systemctl` que inicia `escape-gate` ahora y lo habilita para el arranque automático.
- **Pista visual:** salida de `systemctl status escape-gate` (inactivo y deshabilitado) y `systemctl is-enabled escape-gate` (`disabled`).
- **Actividad:** fichas de comando (`systemctl`, `enable`, `--now`, `start`, `stop`, `restart`, `disable`, `escape-gate`, `&&`, `status`).
- **Pista opcional:** `systemctl enable --now escape-gate` o encadenar `start` y `enable`.
- **Respuesta de referencia:** `systemctl enable --now escape-gate`.
- **Validación:** acepta `enable --now`, `start` seguido de `enable` (con `&&` o `;`), con o sin `.service` y con o sin `sudo`. Rechaza `stop`, `disable`, `mask`, `kill`, `status`, comandos que solo inician o solo habilitan y servicios distintos.

---

## Tabla de puntos por sala

| Sala | Puntos base | Con pista | Penalización aplicada |
|---|---|---|---|
| 1 | 100 | 75 | 25 |
| 2 | 120 | 90 | 30 |
| 3 | 140 | 105 | 35 |
| 4 | 110 | 80 | 30 |
| 5 | 130 | 95 | 35 |
| **Total** | **600** | **445** | **155** |

La penalización solo se aplica cuando el jugador resuelve la sala. Los errores no restan puntos, pero se registran por partida y por sala.
