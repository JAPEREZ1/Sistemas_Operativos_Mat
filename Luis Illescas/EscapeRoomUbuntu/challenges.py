"""Retos privados. Este archivo nunca se sirve al navegador."""

ROOMS = [
    {
        "title": "El bosque de permisos", "icon": "🔐", "kind": "permissions",
        "prompt": "Abre el cofre: dueño con todo, grupo con lectura y ejecución, otros sin acceso.",
        "hint": "r vale 4, w vale 2 y x vale 1. Suma por cada grupo.",
        "answers": {"750"}, "explanation": "rwx = 7; r-x = 5; --- = 0. El permiso es 750.",
    },
    {
        "title": "El fantasma de los procesos", "icon": "👻", "kind": "process",
        "prompt": "El proceso zombi necesita a su padre. Elige el PID del padre del proceso en estado Z.",
        "table": [["PID", "PPID", "ESTADO", "PROCESO"], ["210", "1", "S", "nginx"], ["307", "1", "S", "guardian"], ["412", "307", "Z", "fantasma"], ["533", "210", "S", "mensajero"]],
        "options": ["210", "307", "412", "533"],
        "hint": "Busca la fila Z. PPID indica el PID de su proceso padre.",
        "answers": {"307"}, "explanation": "El zombi es PID 412. Su PPID es 307: ese es su padre.",
    },
    {
        "title": "El puente de la red", "icon": "🌐", "kind": "network",
        "prompt": "DHCP ofrece una IP libre. Red 192.168.10.0/24; rango de entrega .100 a .200.",
        "options": ["192.168.10.0", "192.168.10.101", "192.168.10.255"],
        "hint": "En esta red /24, .0 es red y .255 es broadcast. Revisa también el rango.",
        "answers": {"192.168.10.101"}, "explanation": ".101 está dentro del rango y puede asignarse si está libre.",
    },
    {
        "title": "La torre de los servicios", "icon": "🏰", "kind": "command",
        "prompt": "La puerta web no responde. Forma el comando para reiniciar nginx con systemctl.",
        "tokens": ["sudo", "systemctl", "restart", "nginx", "status", "stop"],
        "hint": "Acción: restart. Servicio: nginx. La orden comienza con sudo systemctl.",
        "answers": {"sudo systemctl restart nginx", "systemctl restart nginx"},
        "explanation": "systemctl restart nginx reinicia el servicio; sudo aporta los privilegios necesarios.",
    },
    {
        "title": "El núcleo de memoria", "icon": "💎", "kind": "memory",
        "prompt": "Último candado: página lógica 2, desplazamiento 12, tamaño de página 64. ¿Dirección física?",
        "table": [["PÁGINA", "MARCO"], ["0", "3"], ["1", "7"], ["2", "5"]],
        "hint": "Busca el marco de la página 2. Dirección física = marco × 64 + desplazamiento.",
        "answers": {"332"}, "explanation": "La página 2 está en el marco 5. 5 × 64 + 12 = 332. ¡Escapaste!",
    },
]


def public_room(index):
    if index >= len(ROOMS):
        return None
    room = ROOMS[index]
    return {"index": index, **{k: v for k, v in room.items() if k not in {"answers", "hint", "explanation"}}}


def check_answer(index, answer):
    return " ".join(answer.strip().split()) in ROOMS[index]["answers"]
