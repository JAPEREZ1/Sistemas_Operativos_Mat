#!/usr/bin/env python3
"""Prueba de concurrencia: 10 jugadores simultáneos sobre ESCAPE OS.

Cada jugador usa su propia sesión (cookies), inicia partida, resuelve las
cinco salas (con respuestas incorrectas y pistas intercaladas) en paralelo y
se comprueba que todas las partidas quedan completadas, persisten en SQLite y
aparecen en el ranking. Al final se borran las partidas de prueba con el panel
administrativo.

Uso:
  python tests/concurrency_test.py --base-url http://127.0.0.1:8000 --admin-password "TuPassword"
  python tests/concurrency_test.py --base-url http://127.0.0.1:8000 --admin-password "..." --players 10
"""
import argparse
import os
import random
import string
import sys
import threading
import time
import urllib.error
import urllib.request
import http.cookiejar
import json


class Client:
    def __init__(self, base_url):
        self.base_url = base_url.rstrip("/")
        self.jar = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.jar))

    def request(self, method, path, body=None, headers=None):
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
            with self.opener.open(req, timeout=60) as resp:
                content = resp.read()
                status = resp.status
        except urllib.error.HTTPError as exc:
            content = exc.read()
            status = exc.code
        try:
            parsed = json.loads(content.decode("utf-8")) if content else None
        except ValueError:
            parsed = None
        return status, parsed


RESULTS = []
RESULTS_LOCK = threading.Lock()


def check(name, condition, detail=""):
    ok = bool(condition)
    with RESULTS_LOCK:
        RESULTS.append((name, ok, detail))
        print(("  [OK]   " if ok else "  [FAIL] ") + name + ("" if ok or not detail else f" -> {detail}"))
    return ok


def random_nickname():
    suffix = "".join(random.choice(string.ascii_uppercase + string.digits) for _ in range(5))
    return f"Conc{suffix}"


def play_player(base_url, index, results):
    nick = random_nickname()
    client = Client(base_url)
    try:
        status, state = client.request("POST", "/api/players/start", {"nickname": nick})
        if status != 201:
            results.append({"nick": nick, "error": f"start status={status} body={state}"})
            return
        game_id = state["game"]["id"]
        expected = 600
        # Varias acciones concurrentes de jugadores distintos: pista y error en algunos.
        if index % 3 == 0:
            status, hint = client.request("POST", "/api/game/hint", {"room_id": 1})
            if status != 200:
                results.append({"nick": nick, "error": f"hint status={status}"})
                return
            expected -= 25
        if index % 4 == 1:
            status, wrong = client.request("POST", "/api/game/answer", {"room_id": 1, "answer": "kill -15 812"})
            if status != 200 or wrong.get("correct") is not False:
                results.append({"nick": nick, "error": f"wrong answer status={status}"})
                return
        answers = [
            (1, "kill -9 812"),
            (2, "788"),
            (3, "P1, P3, P4, P2, P0"),
            (4, "750"),
            (5, "systemctl enable --now escape-gate"),
        ]
        for room_id, answer in answers:
            status, body = client.request("POST", "/api/game/answer", {"room_id": room_id, "answer": answer})
            if status != 200 or not body or body.get("correct") is not True:
                results.append({"nick": nick, "error": f"room {room_id} status={status} body={body}"})
                return
        # Persistencia: nueva petición (simula recargar) con la misma sesión.
        status, final = client.request("GET", "/api/game/state")
        if status != 200 or final["game"]["status"] != "completed" or final["game"]["score"] != expected:
            results.append({"nick": nick, "error": f"final status={status} state={final and final.get('game')}"})
            return
        results.append({"nick": nick, "game_id": game_id, "score": expected})
    except Exception as exc:  # noqa: BLE001
        results.append({"nick": nick, "error": repr(exc)})


def main():
    parser = argparse.ArgumentParser(description="Prueba de concurrencia de ESCAPE OS")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--admin-password", default=os.environ.get("ADMIN_PASSWORD", ""))
    parser.add_argument("--players", type=int, default=10)
    args = parser.parse_args()
    if not args.admin_password:
        print("ERROR: indica --admin-password o la variable de entorno ADMIN_PASSWORD.")
        sys.exit(2)

    print(f"ESCAPE OS · concurrencia · {args.base_url} · jugadores={args.players}")
    results = []
    threads = [
        threading.Thread(target=play_player, args=(args.base_url, i, results))
        for i in range(args.players)
    ]
    start = time.monotonic()
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    elapsed = time.monotonic() - start

    errors = [r for r in results if "error" in r]
    check(f"{args.players} jugadores inician y completan las 5 salas", not errors, str(errors[:3]))
    check(f"{args.players} partidas completadas con puntuación correcta",
          len(results) == args.players and all(r.get("score") in (600, 575) for r in results),
          str(results[:3]))
    print(f"  Tiempo total con {args.players} jugadores en paralelo: {elapsed:.2f} s")

    status, ranking = Client(args.base_url).request("GET", "/api/ranking")
    names = {r["nickname"] for r in (ranking or {}).get("ranking", [])}
    completed = {r["nick"] for r in results if "game_id" in r}
    check("El ranking público incluye jugadores concurrentes",
          status == 200 and len(completed & names) >= min(10, len(completed)),
          f"en_ranking={len(completed & names)}")

    # Limpieza con el panel administrativo.
    admin = Client(args.base_url)
    status, body = admin.request("POST", "/api/admin/login", {"password": args.admin_password})
    if status == 200:
        csrf = body.get("csrf_token", "")
        deleted = 0
        for r in results:
            if "game_id" in r:
                st, _ = admin.request("DELETE", f"/api/admin/games/{r['game_id']}", headers={"X-CSRF-Token": csrf})
                if st == 200:
                    deleted += 1
        check(f"Limpieza: {deleted} partidas de prueba borradas", deleted == len(completed),
              f"deleted={deleted} expected={len(completed)}")
        admin.request("POST", "/api/admin/logout", headers={"X-CSRF-Token": csrf})
    else:
        check("Login admin para limpieza", False, f"status={status}")

    failed = [r for r in RESULTS if not r[1]]
    print("\n" + "=" * 64)
    print(f"RESULTADO: {len(RESULTS) - len(failed)}/{len(RESULTS)} comprobaciones superadas")
    if failed:
        for name, _, detail in failed:
            print(f"  - {name}: {detail}")
        sys.exit(1)


if __name__ == "__main__":
    main()
