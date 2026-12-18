"""Retos privados: Flask valida las soluciones y reproduce los movimientos."""

ROOMS = [
    {
        "title": "CPU Express", "icon": "🚂", "kind": "cpu",
        "prompt": "Todos llegan a la vez. Arma el tren SJF: del trabajo más corto al más largo.",
        "jobs": [{"id": "A", "seconds": 6}, {"id": "C", "seconds": 4}, {"id": "B", "seconds": 2}, {"id": "D", "seconds": 1}],
        "hint": "SJF ejecuta primero el trabajo con menor duración. Compara los segundos de los vagones.",
        "answers": {"D,B,C,A"},
        "explanation": "D → B → C → A. Con todos listos al inicio, SJF elige primero el trabajo más corto.",
    },
    {
        "title": "Cablemanía", "icon": "🔌", "kind": "wires",
        "prompt": "Conecta cada origen con quien recibe su petición. Toca un lado y después el otro.",
        "sources": [{"id": "c", "label": "🌍 Navegador"}, {"id": "n", "label": "🚪 Nginx"}, {"id": "g", "label": "⚙ Gunicorn"}, {"id": "f", "label": "🐍 Flask"}],
        "targets": [{"id": "s", "label": "🗄 SQLite"}, {"id": "f", "label": "🐍 Flask"}, {"id": "n", "label": "🚪 Nginx"}, {"id": "g", "label": "⚙ Gunicorn"}],
        "hint": "El navegador llega a Nginx. Nginx pasa a Gunicorn, que ejecuta Flask; Flask consulta SQLite.",
        "answers": {"c>n,n>g,g>f,f>s"},
        "explanation": "Navegador → Nginx → Gunicorn → Flask → SQLite: así viaja una petición de esta aplicación.",
    },
    {
        "title": "Aduana de paquetes", "icon": "🛡", "kind": "firewall",
        "prompt": "Solo SSH y HTTP salen al público. Clasifica cada paquete en su zona.",
        "packets": [{"port": 8010, "name": "⚙ App interna"}, {"port": 22, "name": "🔑 SSH"}, {"port": 3306, "name": "🗄 MariaDB"}, {"port": 80, "name": "🌐 HTTP"}],
        "hint": "SSH usa 22 y HTTP usa 80. El puerto de la aplicación y el de la base de datos quedan internos.",
        "answers": {"public=22,80|private=3306,8010"},
        "explanation": "Al exterior: 22 y 80. Los servicios internos no necesitan quedar expuestos a los jugadores.",
    },
    {
        "title": "Ruta del respaldo", "icon": "💾", "kind": "pipes",
        "prompt": "Lleva la copia desde SQLite hasta otro disco. Toca las cuatro tuberías para girarlas.",
        "pipes": [5, 3, 0, 0, 12, 5],
        "hint": "La ruta sale a la derecha desde la fila superior, baja por el centro y termina en la fila inferior.",
        "answers": {"10,12,0,0,3,10"},
        "explanation": "La copia llega a otro disco. Un respaldo fuera del disco original permite recuperar los datos si ese disco falla.",
    },
    {
        "title": "Rompe el bloqueo", "icon": "🔓", "kind": "deadlock",
        "prompt": "A tiene el disco y B la red. Ambos necesitan los dos. Libera recursos y termina ambos procesos.",
        "hint": "Pausa uno para liberar su recurso. Entrégalo al otro, ejecútalo y reutiliza los dos recursos para terminar el que falta.",
        "answers": {"rB,nA,xA,dB,nB,xB", "rA,dB,xB,dA,nA,xA"},
        "explanation": "Al liberar un recurso rompiste la espera circular: un proceso terminó, devolvió los recursos y dejó continuar al otro.",
    },
]

def public_room(index):
    if index >= len(ROOMS):
        return None
    room = ROOMS[index]
    return {"index": index, **{k: v for k, v in room.items() if k not in {"answers", "hint", "explanation"}}}

def _deadlock_resolved(answer):
    owners = {"d": "A", "n": "B"}
    finished = set()
    actions = answer.split(",")
    if not 1 <= len(actions) <= 32:
        return False
    for action in actions:
        if len(action) != 2 or action[1] not in {"A", "B"}:
            return False
        operation, process = action
        if process in finished:
            return False
        if operation == "r":
            for resource, owner in owners.items():
                if owner == process:
                    owners[resource] = None
        elif operation in owners:
            if owners[operation] is not None:
                return False
            owners[operation] = process
        elif operation == "x":
            if not all(owner == process for owner in owners.values()):
                return False
            finished.add(process)
            owners = {"d": None, "n": None}
        else:
            return False
    return finished == {"A", "B"}

def check_answer(index, answer):
    if not isinstance(answer, str) or not 0 <= index < len(ROOMS):
        return False
    answer = " ".join(answer.strip().split())
    if ROOMS[index]["kind"] == "deadlock":
        return _deadlock_resolved(answer)
    return answer in ROOMS[index]["answers"]
