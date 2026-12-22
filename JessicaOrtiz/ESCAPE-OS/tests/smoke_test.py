#!/usr/bin/env python3
"""Pruebas de humo de ESCAPE OS contra un servidor EN EJECUCIÓN (HTTP real).

Uso:
  python tests/smoke_test.py --base-url http://127.0.0.1:8000 --admin-password "TuPassword"
  python tests/smoke_test.py --base-url http://127.0.0.1:8001 --suite expiry --admin-password "TuPassword"

La suite "main" inicia dos partidas reales, completa las cinco salas (con
respuestas incorrectas y pistas de por medio), comprueba la persistencia, el
ranking, el panel administrativo, la descarga CSV y el borrado de partidas.
La suite "expiry" necesita un servidor arrancado con GAME_DURATION_SECONDS=5
y comprueba el fin de partida por tiempo agotado y el reinicio.
"""
import argparse
import csv
import io
import json
import os
import random
import re
import string
import sys
import time
import urllib.error
import urllib.request
import http.cookiejar

RESULTS = []


def check(name, condition, detail=""):
    ok = bool(condition)
    RESULTS.append((name, ok, detail))
    if ok:
        print(f"  [OK]   {name}")
    else:
        print(f"  [FAIL] {name}" + (f" -> {detail}" if detail else ""))
    return ok


def section(title):
    print(f"\n== {title} ==")


class Client:
    """Cliente HTTP con cookies propias (simula un navegador)."""

    def __init__(self, base_url):
        self.base_url = base_url.rstrip("/")
        self.jar = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.jar))

    def request(self, method, path, body=None, headers=None, raw=False):
        url = self.base_url + path
        hdrs = {"Accept": "application/json"}
        if headers:
            hdrs.update(headers)
        data = None
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            hdrs["Content-Type"] = "application/json"
        req = urllib.request.Request(url, data=data, method=method, headers=hdrs)
        try:
            with self.opener.open(req, timeout=30) as resp:
                content = resp.read()
                status = resp.status
                resp_headers = {k.lower(): v for k, v in resp.headers.items()}
        except urllib.error.HTTPError as exc:
            content = exc.read()
            status = exc.code
            resp_headers = {k.lower(): v for k, v in exc.headers.items()}
        if raw:
            return status, content, resp_headers
        try:
            parsed = json.loads(content.decode("utf-8")) if content else None
        except ValueError:
            parsed = None
        return status, parsed, resp_headers


def random_nickname(prefix, length=4):
    suffix = "".join(random.choice(string.ascii_uppercase + string.digits) for _ in range(length))
    return f"{prefix}{suffix}"


def static_assets_exist(client, page):
    status, content, _ = client.request("GET", page, raw=True)
    if status != 200:
        return False, f"{page} devolvió {status}"
    assets = sorted(set(re.findall(rb'(?:href|src)="(/static/[^"]+)"', content)))
    for asset in assets:
        asset_path = asset.decode("utf-8")
        asset_status, _, _ = client.request("GET", asset_path, raw=True)
        if asset_status != 200:
            return False, f"{asset_path} devolvió {asset_status}"
    return True, f"{len(assets)} recursos estáticos"


# ============================================================================
# Suite principal
# ============================================================================
def run_main(base_url, admin_password):
    anon = Client(base_url)

    # ------------------------------------------------------------------ páginas
    section("Páginas y recursos estáticos")
    for page in ("/", "/jugar", "/victoria", "/admin"):
        status, content, headers = anon.request("GET", page, raw=True)
        check(f"GET {page} -> 200", status == 200, f"status={status}")
        if page == "/":
            check("Cabecera Content-Security-Policy presente", "content-security-policy" in headers)
            check("Cabecera X-Content-Type-Options: nosniff", headers.get("x-content-type-options") == "nosniff")
            check("Cabecera X-Frame-Options: DENY", headers.get("x-frame-options") == "DENY")
            check("CSS/JS sin scripts inline (CSP script-src 'self')",
                  "script-src 'self'" in headers.get("content-security-policy", ""))
        ok, detail = static_assets_exist(anon, page)
        check(f"Recursos estáticos de {page} responden 200", ok, detail)
    status, _, _ = anon.request("GET", "/ruta-que-no-existe", raw=True)
    check("Ruta inexistente -> 404", status == 404, f"status={status}")
    status, body, _ = anon.request("GET", "/api/ruta-que-no-existe")
    check("API inexistente -> 404 JSON", status == 404 and isinstance(body, dict) and "error" in body)

    # ------------------------------------------------------------ sesión/apodo
    section("Sesión, apodo único y estado inicial")
    status, _, _ = anon.request("GET", "/api/game/state")
    check("GET /api/game/state sin partida -> 401", status == 401, f"status={status}")
    status, summary, _ = anon.request("GET", "/api/game/summary")
    check("GET /api/game/summary sin partida -> 200 has_game=false", status == 200 and summary == {"has_game": False},
          f"status={status} body={summary}")

    for bad in ("ab", "", "   ", "<script>alert(1)</script>", "a" * 17, "apodo;drop", "ñ" * 3 + "!"):
        status, body, _ = anon.request("POST", "/api/players/start", {"nickname": bad})
        check(f"Apodo inválido rechazado: {bad!r}", status == 400 and isinstance(body, dict) and "error" in body,
              f"status={status} body={body}")

    nickname1 = random_nickname("Agente")
    status, state, _ = anon.request("POST", "/api/players/start", {"nickname": nickname1})
    check(f"POST /api/players/start ({nickname1}) -> 201", status == 201, f"status={status} body={state}")
    if status != 201:
        return
    game1_id = state["game"]["id"]
    status, summary, _ = anon.request("GET", "/api/game/summary")
    check("GET /api/game/summary con partida activa", status == 200 and summary.get("has_game") is True and
          summary.get("status") == "active" and summary.get("next_room_id") == 1, f"body={summary}")

    check("Estado inicial: 5 salas", len(state["rooms"]) == 5)
    check("Estado inicial: sala actual = 1", state["current"]["id"] == 1)
    check("Estado inicial: puntuación 0", state["game"]["score"] == 0 and state["game"]["max_score"] == 600)
    check("Estado inicial: partida activa", state["game"]["status"] == "active")
    check("Temporizador inicial ~2400 s", 2280 <= state["remaining_seconds"] <= 2400,
          f"remaining={state['remaining_seconds']}")
    check("Progreso inicial 0%", state["game"]["progress_percent"] == 0 and state["game"]["rooms_solved"] == 0)
    secrets_keys = ("answers", "hint", "validator", "answer_number", "answer_octal", "banker")
    leaked = [k for k in secrets_keys if k in state["current"]]
    check("El estado NO expone respuestas, pista ni validador", not leaked, f"claves filtradas: {leaked}")
    check("Salas 2-5 bloqueadas inicialmente",
          all(r["status"] == "locked" for r in state["rooms"][1:]))

    other = Client(base_url)
    status, body, _ = other.request("POST", "/api/players/start", {"nickname": nickname1})
    check("Apodo duplicado rechazado -> 409", status == 409 and body and body.get("code") == "nickname_taken",
          f"status={status} body={body}")
    status, body, _ = other.request("POST", "/api/players/start", {"nickname": nickname1.upper()})
    check("Apodo duplicado sin distinguir mayúsculas -> 409", status == 409, f"status={status} body={body}")

    # ------------------------------------------------------- sala bloqueada
    section("Desbloqueo progresivo (sala 2 bloqueada al inicio)")
    status, body, _ = anon.request("POST", "/api/game/answer", {"room_id": 2, "answer": "788"})
    check("Responder sala 2 antes de tiempo -> 403 locked", status == 403 and body and body.get("code") == "locked",
          f"status={status} body={body}")
    status, body, _ = anon.request("POST", "/api/game/hint", {"room_id": 2})
    check("Pedir pista de sala bloqueada -> 403", status == 403, f"status={status} body={body}")
    status, body, _ = anon.request("POST", "/api/game/answer", {"room_id": 99, "answer": "x"})
    check("Sala inexistente -> 403/404", status in (403, 404), f"status={status}")
    status, body, _ = anon.request("POST", "/api/game/restart")
    check("Reiniciar con una partida activa -> 409 active", status == 409 and body.get("code") == "active",
          f"status={status} body={body}")
    status, body, _ = anon.request("GET", "/api/game/state")
    check("La partida activa no cambia tras el intento de reinicio",
          body["game"]["id"] == game1_id and body["current"]["id"] == 1 and body["game"]["score"] == 0)

    # ------------------------------------------------------------- sala 1
    section("Sala 1 · El proceso perdido")
    status, body, _ = anon.request("POST", "/api/game/answer", {"room_id": 1, "answer": "kill -15 812"})
    check("Respuesta incorrecta detectada en servidor", status == 200 and body["correct"] is False)
    check("Error contabilizado (errores=1)", body["state"]["game"]["errors"] == 1 and
          body["state"]["rooms"][0]["errors"] == 1)
    check("Puntuación sigue en 0 tras fallar", body["state"]["game"]["score"] == 0)

    status, body, _ = anon.request("POST", "/api/game/hint", {"room_id": 1})
    check("Pista de sala 1 revelada", status == 200 and "kill -9 812" in (body.get("hint") or ""))
    check("Pista contabilizada (pistas=1)", body["state"]["game"]["hints_used"] == 1 and
          body["state"]["current"]["hint_used"] is True)
    check("La pista aparece en el estado", body["state"]["current"]["hint"] == body["hint"])
    status, body, _ = anon.request("POST", "/api/game/hint", {"room_id": 1})
    check("Pedir la misma pista dos veces no suma otra penalización",
          status == 200 and body["new"] is False and body["state"]["game"]["hints_used"] == 1)

    status, body, _ = anon.request("POST", "/api/game/answer", {"room_id": 1, "answer": "kill -9 812"})
    check("Respuesta correcta de sala 1", status == 200 and body["correct"] is True)
    check("Puntos sala 1: 100 - 25 (pista) = 75", body["points_awarded"] == 75 and
          body["hint_penalty_applied"] == 25 and body["state"]["game"]["score"] == 75,
          f"body={ {k: body.get(k) for k in ('points_awarded', 'hint_penalty_applied')} }")
    check("Sala 2 desbloqueada", body["state"]["current"]["id"] == 2 and
          body["state"]["rooms"][1]["status"] == "current" and body["state"]["rooms"][0]["status"] == "solved")

    # ------------------------------------------------- persistencia al recargar
    section("Persistencia del progreso (simula recargar la página)")
    status, state, _ = anon.request("GET", "/api/game/state")
    check("Estado tras recargar: sala actual 2", status == 200 and state["current"]["id"] == 2)
    check("Estado tras recargar: puntuación 75", state["game"]["score"] == 75)
    check("Estado tras recargar: pistas=1, errores=1",
          state["game"]["hints_used"] == 1 and state["game"]["errors"] == 1)
    check("Estado tras recargar: sala 1 resuelta con 75 pts y pista usada",
          state["rooms"][0]["solved"] is True and state["rooms"][0]["points_awarded"] == 75 and
          state["rooms"][0]["hint_used"] is True)
    check("Estado tras recargar: sala 2 sin pista", state["current"]["hint_used"] is False and
          "hint" not in state["current"])
    anon_reload = Client(base_url)  # sin cookies: no debe tener partida
    status, _, _ = anon_reload.request("GET", "/api/game/state")
    check("Otra sesión (sin cookies) no accede a la partida -> 401", status == 401, f"status={status}")

    # ------------------------------------------------------------- sala 2
    section("Sala 2 · La memoria oculta")
    status, body, _ = anon.request("POST", "/api/game/answer", {"room_id": 2, "answer": "512"})
    check("Respuesta incorrecta de sala 2", body["correct"] is False and body["state"]["game"]["errors"] == 2)
    status, body, _ = anon.request("POST", "/api/game/answer", {"room_id": 2, "answer": "788"})
    check("Respuesta correcta de sala 2 (+120)", body["correct"] is True and body["points_awarded"] == 120 and
          body["state"]["game"]["score"] == 195 and body["state"]["current"]["id"] == 3)
    status, body, _ = anon.request("POST", "/api/game/answer", {"room_id": 2, "answer": "788"})
    check("Repetir una sala ya resuelta -> 409 already_solved", status == 409 and body.get("code") == "already_solved",
          f"status={status} body={body}")

    # ------------------------------------------------------------- sala 3
    section("Sala 3 · El bloqueo del sistema")
    status, body, _ = anon.request("POST", "/api/game/answer", {"room_id": 3, "answer": "P0, P1, P2, P3, P4"})
    check("Secuencia insegura rechazada por el servidor", body["correct"] is False and
          body["state"]["game"]["errors"] == 3)
    status, body, _ = anon.request("POST", "/api/game/answer", {"room_id": 3, "answer": "P1, P3, P0, P2, P4"})
    check("Secuencia segura alternativa aceptada (+140)", body["correct"] is True and
          body["points_awarded"] == 140 and body["state"]["game"]["score"] == 335 and
          body["state"]["current"]["id"] == 4)

    # ------------------------------------------------------------- sala 4
    section("Sala 4 · Los permisos secretos")
    status, body, _ = anon.request("POST", "/api/game/answer", {"room_id": 4, "answer": "755"})
    check("Octal incorrecto rechazado", body["correct"] is False and body["state"]["game"]["errors"] == 4)
    status, body, _ = anon.request("POST", "/api/game/answer", {"room_id": 4, "answer": "0750"})
    check("Octal correcto aceptado (+110)", body["correct"] is True and body["points_awarded"] == 110 and
          body["state"]["game"]["score"] == 445 and body["state"]["current"]["id"] == 5)

    # ------------------------------------------------------------- sala 5
    section("Sala 5 · El núcleo del sistema")
    status, body, _ = anon.request("POST", "/api/game/answer", {"room_id": 5, "answer": "systemctl start escape-gate"})
    check("Comando incompleto rechazado", body["correct"] is False and body["state"]["game"]["errors"] == 5)
    status, body, _ = anon.request("POST", "/api/game/answer",
                                   {"room_id": 5, "answer": "systemctl enable --now escape-gate"})
    check("Comando correcto aceptado (+130)", body["correct"] is True and body["points_awarded"] == 130)
    final_state = body["state"]
    check("Partida completada con 575 puntos", final_state["game"]["status"] == "completed" and
          final_state["game"]["score"] == 575 and final_state["game"]["rooms_solved"] == 5,
          f"state={final_state['game']}")
    check("Sin sala actual tras completar", final_state["current"] is None)
    check("Duración registrada", isinstance(final_state["game"]["duration_seconds"], int) and
          final_state["game"]["duration_seconds"] >= 1)
    check("Posición de ranking asignada", isinstance(final_state["rank"], int) and final_state["rank"] >= 1,
          f"rank={final_state.get('rank')}")

    status, body, _ = anon.request("POST", "/api/game/answer", {"room_id": 5, "answer": "systemctl enable --now escape-gate"})
    check("Responder tras completar -> 409 completed", status == 409 and body.get("code") == "completed",
          f"status={status} body={body}")
    status, body, _ = anon.request("POST", "/api/game/hint", {"room_id": 5})
    check("Pedir pista tras completar -> 409 completed", status == 409, f"status={status} body={body}")

    # ------------------------------------------------------------- victoria
    section("Pantalla de victoria y ranking público")
    status, content, _ = anon.request("GET", "/victoria", raw=True)
    check("GET /victoria -> 200", status == 200)
    status, body, _ = anon.request("GET", "/api/game/state")
    check("Estado final persiste: completed y 575 pts",
          status == 200 and body["game"]["status"] == "completed" and body["game"]["score"] == 575)
    status, summary, _ = anon.request("GET", "/api/game/summary")
    check("Resumen tras completar: has_game=true y status=completed",
          status == 200 and summary.get("has_game") is True and summary.get("status") == "completed",
          f"body={summary}")

    section("Jugar otra vez tras completar (botón de la pantalla de victoria)")
    status, replay_state, _ = anon.request("POST", "/api/game/restart")
    check("POST /api/game/restart tras completar -> nueva partida activa",
          status == 200 and replay_state["game"]["status"] == "active" and
          replay_state["current"]["id"] == 1 and replay_state["game"]["score"] == 0 and
          replay_state["game"]["errors"] == 0,
          f"status={status} body={replay_state and replay_state.get('game')}")
    replay_game_id = replay_state["game"]["id"] if status == 200 else None
    check("La nueva partida es distinta de la completada", replay_game_id not in (None, game1_id))
    status, body, _ = anon.request("GET", "/api/game/state")
    check("La partida nueva persiste tras recargar", status == 200 and body["game"]["id"] == replay_game_id
          and body["game"]["status"] == "active")

    # ------------------------------------------------------- segunda partida
    section("Segunda partida (otro jugador, pista en sala 3, secuencia distinta)")
    player2 = Client(base_url)
    nickname2 = random_nickname("Reto")
    status, state2, _ = player2.request("POST", "/api/players/start", {"nickname": nickname2})
    check(f"Segunda partida creada ({nickname2})", status == 201, f"status={status} body={state2}")
    game2_id = state2["game"]["id"]
    steps = [
        (1, "KILL -9 812", 100),
        (2, "788 bytes", 120),
    ]
    for room_id, answer, expected in steps:
        status, body, _ = player2.request("POST", "/api/game/answer", {"room_id": room_id, "answer": answer})
        check(f"Jugador 2 · sala {room_id} correcta (+{expected})", body["correct"] is True and
              body["points_awarded"] == expected, f"body={body and body.get('message')}")
    status, body, _ = player2.request("POST", "/api/game/hint", {"room_id": 3})
    check("Jugador 2 · pista en sala 3", status == 200 and body["state"]["game"]["hints_used"] == 1)
    status, body, _ = player2.request("POST", "/api/game/answer", {"room_id": 3, "answer": "P1 P3 P4 P2 P0"})
    check("Jugador 2 · sala 3 con pista: 140 - 35 = 105 pts", body["correct"] is True and
          body["points_awarded"] == 105 and body["hint_penalty_applied"] == 35,
          f"awarded={body.get('points_awarded')}")
    for room_id, answer, expected in [(4, "750", 110), (5, "systemctl start escape-gate && systemctl enable escape-gate", 130)]:
        status, body, _ = player2.request("POST", "/api/game/answer", {"room_id": room_id, "answer": answer})
        check(f"Jugador 2 · sala {room_id} correcta (+{expected})", body["correct"] is True and
              body["points_awarded"] == expected)
    check("Jugador 2 completa con 565 puntos", body["state"]["game"]["score"] == 565 and
          body["state"]["game"]["status"] == "completed", f"score={body['state']['game']['score']}")

    status, ranking, _ = anon.request("GET", "/api/ranking")
    rows = (ranking or {}).get("ranking", [])
    names = [r["nickname"] for r in rows]
    check("Ranking público incluye a ambos jugadores", nickname1 in names and nickname2 in names, f"names={names}")
    pos1 = names.index(nickname1) if nickname1 in names else -1
    pos2 = names.index(nickname2) if nickname2 in names else -1
    check("Ranking ordenado por puntuación (575 antes que 565)", 0 <= pos1 < pos2, f"pos1={pos1} pos2={pos2}")
    row1 = next((r for r in rows if r["nickname"] == nickname1), {})
    check("Ranking: datos del jugador 1 (575 pts, 5/5 salas)", row1.get("score") == 575 and
          row1.get("rooms_solved") == 5, f"row={row1}")
    leaked_ranking = [k for k in ("answers", "hint", "validator") if any(k in r for r in rows)]
    check("Ranking sin datos sensibles", not leaked_ranking)

    # --------------------------------------------------------------- admin
    section("Panel administrativo: protección y acceso")
    admin = Client(base_url)
    status, _, _ = admin.request("GET", "/api/admin/overview")
    check("Overview sin sesión -> 401", status == 401, f"status={status}")
    status, _, _ = admin.request("GET", "/api/admin/export.csv")
    check("CSV sin sesión -> 401", status == 401, f"status={status}")
    status, _, _ = admin.request("DELETE", f"/api/admin/games/{game1_id}")
    check("Borrar sin sesión -> 401", status == 401, f"status={status}")
    status, body, _ = admin.request("POST", "/api/admin/login", {"password": "contraseña-incorrecta"})
    check("Login admin con contraseña incorrecta -> 401", status == 401 and body.get("code") == "bad_credentials",
          f"status={status} body={body}")
    status, _, _ = admin.request("GET", "/api/admin/overview")
    check("Seguir sin sesión tras fallo de login -> 401", status == 401)
    status, body, _ = admin.request("POST", "/api/admin/login", {"password": admin_password})
    check("Login admin con contraseña correcta -> 200 + CSRF", status == 200 and body.get("authenticated") is True
          and bool(body.get("csrf_token")), f"status={status} body={body}")
    csrf = (body or {}).get("csrf_token", "")
    status, session_info, _ = admin.request("GET", "/api/admin/session")
    check("Sesión admin reconocida", status == 200 and session_info.get("authenticated") is True and
          session_info.get("csrf_token") == csrf)

    section("Panel administrativo: datos, orden y detalle")
    status, overview, _ = admin.request("GET", "/api/admin/overview")
    check("Overview con sesión -> 200", status == 200 and isinstance(overview, dict), f"status={status}")
    games = {g["id"]: g for g in (overview or {}).get("games", [])}
    check("Overview incluye las dos partidas", game1_id in games and game2_id in games,
          f"ids={list(games)}")
    g1 = games.get(game1_id, {})
    g2 = games.get(game2_id, {})
    check("Overview jugador 1: apodo, estado, 575 pts, 5/5, 1 pista, 5 errores",
          g1.get("nickname") == nickname1 and g1.get("status") == "completed" and g1.get("score") == 575 and
          g1.get("rooms_solved") == 5 and g1.get("hints_used") == 1 and g1.get("errors") == 5, f"g1={g1}")
    check("Overview jugador 1: duración registrada", isinstance(g1.get("duration_seconds"), int) and
          g1.get("duration_seconds") >= 1)
    rooms1 = {r["room_id"]: r for r in g1.get("rooms", [])}
    check("Detalle sala 1 jugador 1: resuelta, 75 pts, 1 error, pista sí",
          rooms1.get(1, {}).get("solved") is True and rooms1.get(1, {}).get("points_awarded") == 75 and
          rooms1.get(1, {}).get("errors") == 1 and rooms1.get(1, {}).get("hint_used") is True,
          f"room1={rooms1.get(1)}")
    check("Detalle sala 3 jugador 1: 140 pts, 1 error, sin pista",
          rooms1.get(3, {}).get("points_awarded") == 140 and rooms1.get(3, {}).get("errors") == 1 and
          rooms1.get(3, {}).get("hint_used") is False)
    check("Detalle jugador 2: 565 pts y sala 3 con 105 pts y pista",
          g2.get("score") == 565 and g2.get("hints_used") == 1 and
          {r["room_id"]: r for r in g2.get("rooms", [])}.get(3, {}).get("points_awarded") == 105)
    stats = overview.get("stats", {})
    check("Estadísticas: 2 partidas completadas y 2+ jugadores",
          stats.get("total_games", 0) >= 2 and stats.get("completed", 0) >= 2 and
          stats.get("total_players", 0) >= 2, f"stats={stats}")
    check("Estadísticas: errores y pistas totales contabilizados",
          stats.get("total_errors", 0) >= 5 and stats.get("total_hints", 0) >= 2, f"stats={stats}")
    check("Estadísticas: media y mejor puntuación", stats.get("best_score", 0) >= 575 and
          stats.get("avg_score", 0) > 0)

    section("Exportación CSV")
    status, content, headers = admin.request("GET", "/api/admin/export.csv", raw=True)
    check("GET /api/admin/export.csv -> 200", status == 200, f"status={status}")
    check("Content-Type CSV", headers.get("content-type", "").startswith("text/csv"), headers.get("content-type"))
    check("Content-Disposition attachment .csv", "attachment" in headers.get("content-disposition", "") and
          ".csv" in headers.get("content-disposition", ""), headers.get("content-disposition"))
    check("CSV con BOM UTF-8", content.startswith(b"\xef\xbb\xbf"))
    csv_text = content.decode("utf-8-sig")
    csv_rows = list(csv.reader(io.StringIO(csv_text), delimiter=";"))
    header = csv_rows[0] if csv_rows else []
    check("Cabecera CSV completa (13 + 20 columnas)",
          header[:5] == ["id_partida", "apodo", "estado", "puntuacion", "puntuacion_maxima"] and
          len(header) == 33 and "sala5_pista" in header, f"len={len(header)} header={header[:8]}")
    by_nick = {}
    for row in csv_rows[1:]:
        if len(row) > 2:
            by_nick.setdefault(row[1], []).append(row)
    check("CSV contiene a los dos jugadores", nickname1 in by_nick and nickname2 in by_nick,
          f"nombres={list(by_nick)}")
    idx = {name: i for i, name in enumerate(header)}
    row1csv = next((r for r in by_nick.get(nickname1, []) if r[idx["estado"]] == "Completada"), None)
    check("CSV incluye la partida completada del jugador 1", row1csv is not None)
    if row1csv:
        row = row1csv
        check("CSV jugador 1: 575 pts, 5 salas, 5 errores, 1 pista",
              row[idx["puntuacion"]] == "575" and row[idx["salas_completadas"]] == "5" and
              row[idx["errores"]] == "5" and row[idx["pistas"]] == "1", f"row={row[:12]}")
        check("CSV jugador 1: sala1 y sala2 con pista/errores correctos",
              row[idx["sala1_pista"]] == "Sí" and row[idx["sala1_puntos"]] == "75" and
              row[idx["sala1_errores"]] == "1" and row[idx["sala2_puntos"]] == "120" and
              row[idx["sala2_errores"]] == "1")
        check("CSV jugador 1: estado Completada y tiempo informado",
              row[idx["estado"]] == "Completada" and row[idx["tiempo_segundos"]].isdigit())
    check("Cabecera X-Export-Rows presente", headers.get("x-export-rows", "").isdigit(), headers.get("x-export-rows"))

    section("Borrado de partidas desde el panel")
    status, body, _ = admin.request("DELETE", f"/api/admin/games/{game2_id}")
    check("Borrar sin token CSRF -> 403", status == 403 and body.get("code") == "csrf", f"status={status} body={body}")
    status, body, _ = admin.request("DELETE", f"/api/admin/games/{game2_id}", headers={"X-CSRF-Token": "falso"})
    check("Borrar con token CSRF incorrecto -> 403", status == 403, f"status={status}")
    status, body, _ = admin.request("DELETE", f"/api/admin/games/{game2_id}", headers={"X-CSRF-Token": csrf})
    check("Borrar partida del jugador 2 con CSRF -> 200", status == 200 and body.get("deleted") is True,
          f"status={status} body={body}")
    status, overview_after, _ = admin.request("GET", "/api/admin/overview")
    remaining_ids = [g["id"] for g in (overview_after or {}).get("games", [])]
    check("La partida borrada ya no aparece en el panel", game2_id not in remaining_ids, f"ids={remaining_ids}")
    status, body, _ = admin.request("DELETE", f"/api/admin/games/{game2_id}", headers={"X-CSRF-Token": csrf})
    check("Borrar una partida inexistente -> 404", status == 404, f"status={status} body={body}")

    status, ranking, _ = anon.request("GET", "/api/ranking")
    names = [r["nickname"] for r in (ranking or {}).get("ranking", [])]
    check("El jugador 2 desaparece del ranking público", nickname2 not in names, f"names={names}")

    # El apodo del jugador 2 queda libre tras borrar su única partida
    freed = Client(base_url)
    status, freed_state, _ = freed.request("POST", "/api/players/start", {"nickname": nickname2})
    check("El apodo del jugador borrado queda libre para reutilizarse", status == 201, f"status={status} body={freed_state}")
    freed_game_id = freed_state["game"]["id"] if status == 201 else None

    section("Cierre de sesión administrativa")
    status, body, _ = admin.request("POST", "/api/admin/logout")
    check("Logout sin CSRF -> 403", status == 403, f"status={status}")
    status, body, _ = admin.request("POST", "/api/admin/logout", headers={"X-CSRF-Token": csrf})
    check("Logout admin -> 200", status == 200 and body.get("authenticated") is False, f"status={status} body={body}")
    status, _, _ = admin.request("GET", "/api/admin/overview")
    check("Overview tras cerrar sesión -> 401", status == 401, f"status={status}")

    section("Limpieza de datos de prueba")
    admin2 = Client(base_url)
    status, body, _ = admin2.request("POST", "/api/admin/login", {"password": admin_password})
    csrf2 = (body or {}).get("csrf_token", "")
    if freed_game_id:
        status, _, _ = admin2.request("DELETE", f"/api/admin/games/{freed_game_id}", headers={"X-CSRF-Token": csrf2})
        check("Limpieza: partida reutilizada eliminada", status == 200)
    if replay_game_id:
        status, _, _ = admin2.request("DELETE", f"/api/admin/games/{replay_game_id}", headers={"X-CSRF-Token": csrf2})
        check("Limpieza: partida de 'Jugar otra vez' eliminada", status == 200)
    status, _, _ = admin2.request("DELETE", f"/api/admin/games/{game1_id}", headers={"X-CSRF-Token": csrf2})
    check("Limpieza: partida del jugador 1 eliminada", status == 200)
    status, _, _ = anon.request("GET", "/api/game/state")
    check("La sesión del jugador 1 deja de ser válida tras borrar sus partidas -> 401", status == 401,
          f"status={status}")
    status, overview_final, _ = admin2.request("GET", "/api/admin/overview")
    ids_final = [g["id"] for g in (overview_final or {}).get("games", [])]
    check("Las partidas de prueba ya no están en la base de datos",
          all(gid not in ids_final for gid in (game1_id, game2_id, replay_game_id, freed_game_id) if gid),
          f"ids={ids_final}")


# ============================================================================
# Suite de expiración (servidor con GAME_DURATION_SECONDS=5)
# ============================================================================
def run_expiry(base_url, admin_password):
    client = Client(base_url)
    nickname = random_nickname("Tiempo")

    section("Temporizador: fin de partida por tiempo agotado")
    status, state, _ = client.request("POST", "/api/players/start", {"nickname": nickname})
    check(f"Partida creada ({nickname})", status == 201, f"status={status} body={state}")
    if status != 201:
        return
    old_game_id = state["game"]["id"]
    check("Temporizador corto (<= 5 s)", 1 <= state["remaining_seconds"] <= 5,
          f"remaining={state['remaining_seconds']}")
    print("  ... esperando a que expire el temporizador (6,5 s)")
    time.sleep(6.5)
    status, state, _ = client.request("GET", "/api/game/state")
    check("Estado tras expirar: expired y 0 s restantes",
          status == 200 and state["game"]["status"] == "expired" and state["remaining_seconds"] == 0,
          f"status={status} state={state and state.get('game')}")
    check("Estado tras expirar: sin sala actual", state["current"] is None)
    status, body, _ = client.request("POST", "/api/game/answer", {"room_id": 1, "answer": "kill -9 812"})
    check("Responder con tiempo agotado -> 409 expired", status == 409 and body.get("code") == "expired",
          f"status={status} body={body}")
    status, body, _ = client.request("POST", "/api/game/hint", {"room_id": 1})
    check("Pedir pista con tiempo agotado -> 409 expired", status == 409 and body.get("code") == "expired",
          f"status={status} body={body}")
    status, state, _ = client.request("POST", "/api/game/restart")
    check("Reintentar misión -> nueva partida activa en sala 1",
          status == 200 and state["game"]["status"] == "active" and state["current"]["id"] == 1 and
          state["game"]["score"] == 0 and state["game"]["errors"] == 0, f"status={status} body={state}")
    new_game_id = state["game"]["id"] if status == 200 else None
    check("Nueva partida con temporizador renovado", state["remaining_seconds"] > 0 and new_game_id != old_game_id)
    status, state, _ = client.request("GET", "/api/game/state")
    check("La nueva partida persiste tras recargar", status == 200 and state["game"]["id"] == new_game_id and
          state["game"]["status"] == "active")

    section("Panel administrativo: partida expirada visible y borrable")
    admin = Client(base_url)
    status, body, _ = admin.request("POST", "/api/admin/login", {"password": admin_password})
    check("Login admin", status == 200 and body.get("authenticated") is True, f"status={status} body={body}")
    csrf = (body or {}).get("csrf_token", "")
    status, overview, _ = admin.request("GET", "/api/admin/overview")
    mine = [g for g in (overview or {}).get("games", []) if g["nickname"] == nickname]
    statuses = sorted(g["status"] for g in mine)
    check("El panel muestra la partida expirada y la nueva activa", statuses == ["active", "expired"],
          f"statuses={statuses}")
    for g in mine:
        status, _, _ = admin.request("DELETE", f"/api/admin/games/{g['id']}", headers={"X-CSRF-Token": csrf})
        check(f"Borrada partida #{g['id']} ({g['status']})", status == 200, f"status={status}")
    admin.request("POST", "/api/admin/logout", headers={"X-CSRF-Token": csrf})


def main():
    parser = argparse.ArgumentParser(description="Pruebas de humo HTTP de ESCAPE OS")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--admin-password", default=os.environ.get("ADMIN_PASSWORD", ""))
    parser.add_argument("--suite", choices=("main", "expiry"), default="main")
    args = parser.parse_args()

    if not args.admin_password:
        print("ERROR: indica --admin-password o la variable de entorno ADMIN_PASSWORD.")
        sys.exit(2)

    print(f"ESCAPE OS · pruebas de humo · {args.base_url} · suite={args.suite}")
    if args.suite == "main":
        run_main(args.base_url, args.admin_password)
    else:
        run_expiry(args.base_url, args.admin_password)

    failed = [r for r in RESULTS if not r[1]]
    print("\n" + "=" * 64)
    print(f"RESULTADO: {len(RESULTS) - len(failed)}/{len(RESULTS)} comprobaciones superadas")
    if failed:
        print("FALLOS:")
        for name, _, detail in failed:
            print(f"  - {name}: {detail}")
        sys.exit(1)
    print("Todas las comprobaciones superadas.")


if __name__ == "__main__":
    main()
