"""Definición de las cinco salas y validadores de respuestas (servidor).

Las respuestas correctas y los validadores NUNCA se envían al frontend:
solo se expone la vista pública de cada sala.
"""
import copy
import re
import unicodedata

# --------------------------------------------------------------------------
# Datos del algoritmo del banquero (Sala 3)
# --------------------------------------------------------------------------
_BANKER_ALLOCATION = {
    "P0": [0, 1, 0],
    "P1": [2, 0, 0],
    "P2": [3, 0, 2],
    "P3": [2, 1, 1],
    "P4": [0, 0, 2],
}
_BANKER_MAX = {
    "P0": [7, 5, 3],
    "P1": [3, 2, 2],
    "P2": [9, 0, 2],
    "P3": [2, 2, 2],
    "P4": [4, 3, 3],
}
_BANKER_AVAILABLE = [3, 3, 2]

ROOMS = [
    {
        "id": 1,
        "key": "proceso-perdido",
        "title": "El proceso perdido",
        "theme": "Procesos de Linux",
        "points": 100,
        "hint_penalty": 25,
        "story": [
            "La puerta principal del laboratorio se ha cerrado. En la consola del servidor, "
            "un proceso desconocido consume casi toda la CPU y mantiene bloqueado el mecanismo de salida.",
            "El sistema te muestra la lista de procesos activos. Identifica al intruso y termínalo "
            "de forma inmediata: debe ser una señal que el proceso no pueda ignorar.",
        ],
        "mission": "Escribe el comando que termina de forma inmediata al proceso intruso (usa su PID).",
        "clue": {
            "type": "terminal",
            "title": "escape@os: ~ — monitor de procesos",
            "lines": [
                [["escape@os:~$ ", "prompt"], ["ps -eo pid,user,pcpu,stat,comm", "cmd"]],
                [["  PID USER     %CPU STAT COMMAND", "muted"]],
                [["    1 root      0.1 Ss   systemd", "out"]],
                [["  412 root      0.0 S    sshd", "out"]],
                [["  521 escape    0.3 S    bash", "out"]],
                [["  812 escape   99.7 R    loop.sh", "bad"]],
                [["  813 escape    0.0 S    sleep 300", "out"]],
            ],
        },
        "widget": {
            "type": "chips",
            "title": "Consola rápida",
            "help": "Pulsa las piezas para construir el comando. Puedes editar la respuesta antes de comprobarla.",
            "tokens": [
                "kill", "-9", "-15", "-SIGKILL", "SIGKILL", "812", "813", "412",
                "ps", "top", "pkill", "killall", "loop.sh",
            ],
        },
        "input": {
            "type": "text",
            "monospace": True,
            "placeholder": "Ej.: comando de Linux",
            "aria_label": "Comando para terminar el proceso intruso",
        },
        "hint": "El intruso es el proceso 812 (loop.sh, 99,7 % de CPU). Usa la señal SIGKILL, "
                "que se escribe con la opción -9: kill -9 812.",
        "answers": [
            "kill -9 812",
            "kill -sigkill 812",
            "kill -s sigkill 812",
            "kill -s 9 812",
            "kill -s kill 812",
            "kill -kill 812",
            "kill -n 9 812",
            "kill --signal 9 812",
            "kill --signal=sigkill 812",
            "kill --signal=9 812",
            "pkill -9 loop.sh",
            "pkill -sigkill loop.sh",
            "pkill -9 -f loop.sh",
            "killall -9 loop.sh",
            "killall -sigkill loop.sh",
        ],
        "validator": "exact",
    },
    {
        "id": 2,
        "key": "memoria-oculta",
        "title": "La memoria oculta",
        "theme": "Administración de memoria",
        "points": 120,
        "hint_penalty": 30,
        "story": [
            "La compuerta de la sala de servidores exige una dirección física exacta. La memoria "
            "trabaja con paginación: cada dirección lógica se divide en una página y un desplazamiento, "
            "y cada página se almacena en un marco de memoria física.",
            "Un proceso solicita la dirección lógica 1300. El sistema usa páginas de 256 bytes y la "
            "tabla de páginas indica que la página 5 está en el marco 3.",
        ],
        "mission": "Calcula la dirección física correspondiente a la dirección lógica 1300. Escribe solo el número.",
        "clue": {
            "type": "paging",
            "title": "Unidad de gestión de memoria (MMU)",
            "page_size": 256,
            "logical_address": 1300,
            "highlight_page": 5,
            "page_table": [
                {"page": 0, "frame": 7},
                {"page": 1, "frame": 2},
                {"page": 2, "frame": 9},
                {"page": 3, "frame": 4},
                {"page": 4, "frame": 1},
                {"page": 5, "frame": 3},
                {"page": 6, "frame": 8},
                {"page": 7, "frame": 5},
            ],
            "steps": [
                "Página = dirección lógica ÷ tamaño de página (división entera)",
                "Desplazamiento = dirección lógica − página × tamaño de página",
                "Marco = valor de la página en la tabla de páginas",
                "Dirección física = marco × tamaño de página + desplazamiento",
            ],
        },
        "widget": None,
        "input": {
            "type": "numeric",
            "monospace": True,
            "placeholder": "Ej.: 1024",
            "aria_label": "Dirección física en bytes",
        },
        "hint": "Paso 1: página = 1300 ÷ 256 = 5. Paso 2: desplazamiento = 1300 − (5 × 256) = 20. "
                "Paso 3: dirección física = (marco × 256) + desplazamiento = (3 × 256) + 20.",
        "answer_number": 788,
        "validator": "numeric",
    },
    {
        "id": 3,
        "key": "bloqueo-sistema",
        "title": "El bloqueo del sistema",
        "theme": "Interbloqueos",
        "points": 140,
        "hint_penalty": 35,
        "story": [
            "Cinco procesos compiten por tres tipos de recursos y el sistema está al borde del "
            "interbloqueo total. La compuerta solo se abrirá si le entregas una secuencia segura "
            "de ejecución.",
            "Aplica el algoritmo del banquero: elige un proceso cuyo Need sea menor o igual que "
            "Available, ejecútalo hasta que termine, libera sus recursos y continúa con el siguiente.",
        ],
        "mission": "Escribe una secuencia segura completa con los cinco procesos, por ejemplo: P1, P3, P4, P2, P0. "
                   "Cualquier secuencia válida es aceptada.",
        "clue": {
            "type": "banker",
            "title": "Estado actual del sistema (algoritmo del banquero)",
            "available": _BANKER_AVAILABLE,
            "resources": ["A", "B", "C"],
            "processes": [
                {
                    "pid": pid,
                    "allocation": _BANKER_ALLOCATION[pid],
                    "max": _BANKER_MAX[pid],
                    "need": [
                        _BANKER_MAX[pid][i] - _BANKER_ALLOCATION[pid][i] for i in range(3)
                    ],
                }
                for pid in ("P0", "P1", "P2", "P3", "P4")
            ],
            "note": "Need = Max − Allocation. Un proceso puede ejecutarse si Need ≤ Available.",
        },
        "widget": {
            "type": "sequence",
            "title": "Secuencia de ejecución",
            "help": "Pulsa los procesos en el orden en que deben ejecutarse. Vuelve a pulsar uno para quitarlo.",
            "tokens": ["P0", "P1", "P2", "P3", "P4"],
        },
        "input": {
            "type": "text",
            "monospace": True,
            "placeholder": "Ej.: P1, P3, P4, P2, P0",
            "aria_label": "Secuencia segura de procesos",
        },
        "hint": "Con Available (3, 3, 2), solo P1 puede ejecutarse primero porque su Need es (1, 2, 2). "
                "Al terminar libera su Allocation (2, 0, 0) y Available pasa a (5, 3, 2). Desde ahí, P3 es el siguiente.",
        "validator": "banker",
    },
    {
        "id": 4,
        "key": "permisos-secretos",
        "title": "Los permisos secretos",
        "theme": "Permisos de archivos Linux",
        "points": 110,
        "hint_penalty": 30,
        "story": [
            "El script que abre la última puerta está protegido por permisos estrictos. Solo el "
            "propietario puede leerlo, modificarlo y ejecutarlo; el grupo puede leerlo y ejecutarlo; "
            "el resto del sistema no tiene ningún acceso.",
            "El listado del archivo muestra la cadena -rwxr-x---. Configura los permisos en el panel "
            "y descubre su equivalente octal.",
        ],
        "mission": "Ajusta los permisos de backup.sh a -rwxr-x--- y escribe su valor octal (tres dígitos).",
        "clue": {
            "type": "permissions",
            "title": "ls -l /srv/escape/backup.sh",
            "file": "backup.sh",
            "symbolic": "rwxr-x---",
            "line": "-rwxr-x--- 1 root escape 2048 dic 21 09:00 backup.sh",
        },
        "widget": {
            "type": "permissions",
            "title": "Panel de permisos de backup.sh",
            "help": "Activa o desactiva los permisos y observa la representación simbólica del archivo.",
            "groups": ["Propietario", "Grupo", "Otros"],
            "bits": [["Lectura", "r"], ["Escritura", "w"], ["Ejecución", "x"]],
            "target": "rwxr-x---",
        },
        "input": {
            "type": "text",
            "monospace": True,
            "placeholder": "Ej.: 644",
            "aria_label": "Equivalente octal de los permisos",
        },
        "hint": "Cada permiso vale: r = 4, w = 2, x = 1. Propietario rwx = 4+2+1 = 7. "
                "Grupo r-x = 4+0+1 = 5. Otros --- = 0.",
        "validator": "octal",
        "answer_octal": "750",
    },
    {
        "id": 5,
        "key": "nucleo-sistema",
        "title": "El núcleo del sistema",
        "theme": "Servicios de Linux",
        "points": 130,
        "hint_penalty": 35,
        "story": [
            "La compuerta de salida depende del servicio escape-gate. Está detenido y deshabilitado: "
            "si el servidor se reinicia ahora mismo, la compuerta no volverá a arrancar.",
            "Necesitas iniciarlo en este momento y habilitarlo para que arranque automáticamente "
            "en cada reinicio del sistema.",
        ],
        "mission": "Escribe el comando de systemctl que inicia escape-gate ahora y lo habilita para el "
                   "arranque automático. Puedes usar --now o encadenar dos comandos.",
        "clue": {
            "type": "terminal",
            "title": "escape@os: ~ — estado del servicio",
            "lines": [
                [["escape@os:~$ ", "prompt"], ["systemctl status escape-gate", "cmd"]],
                [["○ escape-gate.service - ESCAPE OS Gate Daemon", "out"]],
                [["     Loaded: loaded (/etc/systemd/system/escape-gate.service; disabled; preset: enabled)", "warn"]],
                [["     Active: inactive (dead)", "bad"]],
                [["", "out"]],
                [["escape@os:~$ ", "prompt"], ["systemctl is-enabled escape-gate", "cmd"]],
                [["disabled", "bad"]],
            ],
        },
        "widget": {
            "type": "chips",
            "title": "Consola rápida",
            "help": "Pulsa las piezas para construir el comando. Puedes editar la respuesta antes de comprobarla.",
            "tokens": [
                "systemctl", "enable", "--now", "start", "stop", "restart", "disable",
                "escape-gate", "&&", "status",
            ],
        },
        "input": {
            "type": "text",
            "monospace": True,
            "placeholder": "Ej.: systemctl ...",
            "aria_label": "Comando para iniciar y habilitar el servicio escape-gate",
        },
        "hint": "El comando que habilita y arranca a la vez es: systemctl enable --now escape-gate. "
                "También vale encadenar systemctl start escape-gate && systemctl enable escape-gate.",
        "validator": "systemctl",
    },
]

ROOMS_BY_ID = {room["id"]: room for room in ROOMS}
TOTAL_ROOMS = len(ROOMS)
MAX_SCORE = sum(room["points"] for room in ROOMS)

_PUBLIC_FIELDS = ("id", "title", "theme", "points", "hint_penalty", "story", "mission", "clue", "widget", "input")


def get_room(room_id):
    return ROOMS_BY_ID.get(room_id)


def public_room(room):
    """Copia de la sala sin respuestas, pistas ni validadores."""
    return {field: copy.deepcopy(room[field]) for field in _PUBLIC_FIELDS}


def room_summary(room):
    return {
        "id": room["id"],
        "title": room["title"],
        "theme": room["theme"],
        "points": room["points"],
        "hint_penalty": room["hint_penalty"],
    }


# --------------------------------------------------------------------------
# Normalización y validación (siempre en el servidor)
# --------------------------------------------------------------------------
def normalize_text(raw):
    text = unicodedata.normalize("NFKC", str(raw))
    text = text.replace("`", "").replace("’", "'").strip().lower()
    text = re.sub(r"\s+", " ", text)
    return text


def _validate_banker(raw):
    """Acepta CUALQUIER secuencia segura válida del algoritmo del banquero."""
    matches = re.findall(r"p\s*([0-9])", normalize_text(raw))
    if len(matches) != len(_BANKER_ALLOCATION):
        return False
    order = [f"P{m}" for m in matches]
    if sorted(order) != sorted(_BANKER_ALLOCATION):
        return False
    work = list(_BANKER_AVAILABLE)
    for pid in order:
        need = [(_BANKER_MAX[pid][i] - _BANKER_ALLOCATION[pid][i]) for i in range(3)]
        if any(need[i] > work[i] for i in range(3)):
            return False
        work = [work[i] + _BANKER_ALLOCATION[pid][i] for i in range(3)]
    return True


def _validate_octal(raw):
    text = normalize_text(raw).replace(" ", "")
    match = re.fullmatch(r"0?([0-7]{3})", text)
    return bool(match) and match.group(1) == ROOMS_BY_ID[4]["answer_octal"]


def _validate_numeric(raw, expected):
    text = normalize_text(raw).replace(" ", "")
    match = re.fullmatch(r"(\d+)(bytes|byte|b)?", text)
    return bool(match) and int(match.group(1)) == expected


def _validate_systemctl(raw):
    """Valida comandos de systemctl para iniciar y habilitar escape-gate.

    Acepta variantes como:
      systemctl enable --now escape-gate
      systemctl enable --now escape-gate.service
      systemctl start escape-gate && systemctl enable escape-gate
      systemctl enable escape-gate; systemctl start escape-gate
    """
    text = normalize_text(raw)
    text = text.replace(".service", "")
    if "escape-gate" not in text or "systemctl" not in text:
        return False
    for forbidden in (" stop ", " disable ", " mask ", " kill ", " status ", " is-active "):
        if forbidden in f" {text} ":
            return False
    if re.search(r"\b(stop|disable|mask)\b", text):
        return False

    # Separa comandos encadenados (&&, ;, ||, saltos de línea, "y", "then").
    segments = re.split(r"&&|\|\||;|\bthen\b", text)
    enable_only = False
    start_only = False
    for segment in segments:
        tokens = segment.strip().split()
        if "systemctl" not in tokens or "escape-gate" not in tokens:
            continue
        if "enable" in tokens and "--now" in tokens:
            return True
        if "enable" in tokens:
            enable_only = True
        if "start" in tokens:
            start_only = True
    return enable_only and start_only


def validate_answer(room, raw_answer):
    """Comprueba la respuesta de una sala. Devuelve True o False."""
    if not isinstance(raw_answer, str):
        return False
    raw_answer = raw_answer.strip()
    if not raw_answer or len(raw_answer) > 200:
        return False

    validator = room["validator"]
    text = normalize_text(raw_answer)

    if validator == "exact":
        # Se admite un punto y coma final ("kill -9 812;"), pero no comandos encadenados.
        return text.rstrip(";").strip() in room["answers"]
    if validator == "numeric":
        return _validate_numeric(text, room["answer_number"])
    if validator == "banker":
        return _validate_banker(raw_answer)
    if validator == "octal":
        return _validate_octal(raw_answer)
    if validator == "systemctl":
        return _validate_systemctl(raw_answer)
    return False
