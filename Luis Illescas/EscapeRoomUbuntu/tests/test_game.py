import csv
import io
import os
import secrets
import sqlite3
import sys
import tempfile
import time
import unittest
from contextlib import closing
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
bootstrap = tempfile.TemporaryDirectory()
os.environ.setdefault("SECRET_KEY", secrets.token_hex(32))
os.environ.setdefault("CLAVE_ADMIN", secrets.token_urlsafe(20))
os.environ.setdefault("DB_PATH", str(Path(bootstrap.name) / "bootstrap.db"))
from app import create_app
from challenges import ROOMS, check_answer


class EscapeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.config = {"TESTING": True, "SECRET_KEY": secrets.token_hex(32), "CLAVE_ADMIN": secrets.token_urlsafe(20),
                       "DB_PATH": str(Path(self.temp.name) / "juego.db"), "DURACION_MIN": 40, "ANSWER_COOLDOWN": 0}
        self.app = create_app(self.config)
        self.client = self.app.test_client()
        self.csrf = self.client.get("/api/state").json["csrf"]

    def tearDown(self):
        self.temp.cleanup()

    def post(self, url, data, client=None, csrf=None):
        return (client or self.client).post(url, json=data, headers={"X-CSRF-Token": csrf or self.csrf})

    def start(self, name="Luis_01"):
        response = self.post("/api/start", {"nickname": name})
        self.assertEqual(response.status_code, 201)
        return response.json

    def login_admin(self):
        return self.client.post("/admin/login", data={"csrf_token": self.csrf, "password": self.config["CLAVE_ADMIN"]})

    def test_unique_nickname_and_persistent_resume(self):
        game = self.start()
        self.assertEqual(game["game"]["score"], 1000)
        self.post("/api/answer", {"room": 0, "answer": next(iter(ROOMS[0]["answers"]))})
        cookie = self.client.get_cookie("tuxito_escape").value
        restarted_app = create_app(self.config)
        reconnected = restarted_app.test_client()
        reconnected.set_cookie("tuxito_escape", cookie)
        state = reconnected.get("/api/state").json["game"]
        self.assertEqual(state["room"], 1)
        self.assertEqual(state["nickname"], "Luis_01")
        other = restarted_app.test_client()
        token = other.get("/api/state").json["csrf"]
        self.assertEqual(self.post("/api/start", {"nickname": "luis_01"}, other, token).status_code, 409)

    def test_errors_hints_and_scoring_are_saved_once(self):
        self.start()
        wrong = self.post("/api/answer", {"room": 0, "answer": "777"}).json
        self.assertFalse(wrong["correct"])
        self.assertEqual(wrong["game"]["errors"], 1)
        self.assertEqual(wrong["game"]["score"], 990)
        hint1 = self.post("/api/hint", {"room": 0}).json
        hint2 = self.post("/api/hint", {"room": 0}).json
        self.assertEqual(hint1["game"]["score"], 965)
        self.assertEqual(hint2["game"]["score"], 965)
        self.assertEqual(hint2["game"]["hints"], 1)
        resumed = self.client.get("/api/state").json["game"]
        self.assertTrue(resumed["hint_used"])
        self.assertTrue(resumed["hint"])
        solved = self.post("/api/answer", {"room": 0, "answer": next(iter(ROOMS[0]["answers"]))}).json
        self.assertEqual(solved["game"]["score"], 965)

    def test_five_rooms_server_validation_and_no_skipping(self):
        state = self.start()
        self.assertEqual(self.post("/api/answer", {"room": 4, "answer": "332"}).status_code, 409)
        for i, room in enumerate(ROOMS):
            self.assertNotIn("answers", state["game"]["challenge"])
            self.assertNotIn("hint", state["game"]["challenge"])
            self.assertNotIn("explanation", state["game"]["challenge"])
            state = self.post("/api/answer", {"room": i, "answer": next(iter(room["answers"]))}).json
            self.assertTrue(state["correct"])
            self.assertEqual(state["game"]["room"], i + 1)
            self.assertEqual(self.post("/api/answer", {"room": i, "answer": next(iter(room["answers"]))}).status_code, 409)
        self.assertEqual(state["game"]["status"], "won")
        self.assertIsNone(state["game"]["challenge"])
        self.assertEqual(state["game"]["score"], 1000)

    def test_timer_is_enforced_by_server_and_survives_reload(self):
        self.start()
        with closing(sqlite3.connect(self.config["DB_PATH"])) as db:
            db.execute("UPDATE games SET expires=?", (time.time() - 1,))
            db.commit()
        state = self.client.get("/api/state").json["game"]
        self.assertEqual(state["status"], "expired")
        self.assertEqual(state["remaining_seconds"], 0)
        self.assertEqual(self.post("/api/answer", {"room": 0, "answer": next(iter(ROOMS[0]["answers"])), "remaining_seconds": 999999}).status_code, 409)
        again = self.post("/api/start", {"nickname": "OtroJugador"}).json["game"]
        self.assertEqual(again["status"], "expired")

    def test_csrf_authentication_and_malformed_requests(self):
        self.assertEqual(self.client.post("/api/start", json={"nickname": "Intruso"}).status_code, 403)
        self.assertEqual(self.client.post("/api/start", json=[1], headers={"X-CSRF-Token": self.csrf}).status_code, 400)
        self.assertEqual(self.post("/api/answer", {"room": 0, "answer": next(iter(ROOMS[0]["answers"]))}).status_code, 401)
        self.assertEqual(self.client.get("/admin/resultados.csv").status_code, 302)
        self.assertEqual(self.client.get("/challenges.py").status_code, 404)
        self.assertEqual(self.client.get("/app.py").status_code, 404)
        for name in ["game.js", "art.js", "minigames.js"]:
            with self.client.get("/static/" + name) as response:
                text = response.get_data(as_text=True)
            self.assertNotIn('"answers"', text)
            self.assertNotIn("CREATE DATABASE aula;", text)
        self.start()
        self.assertEqual(self.post("/api/hint", {"room": True}).status_code, 409)

    def test_admin_ranking_csv_and_delete(self):
        self.start("-Luis")
        self.assertNotIn("-Luis", self.client.get("/admin").get_data(as_text=True))
        self.assertEqual(self.login_admin().status_code, 302)
        self.assertIn("-Luis", self.client.get("/admin").get_data(as_text=True))
        exported = self.client.get("/admin/resultados.csv")
        self.assertEqual(exported.status_code, 200)
        rows = list(csv.reader(io.StringIO(exported.data.decode("utf-8-sig"))))
        self.assertEqual(rows[1][0], "'-Luis")
        self.assertEqual(self.client.post("/admin/delete", data={"csrf_token": self.csrf, "game_id": "ALL", "confirm": "no"}).status_code, 400)
        with closing(sqlite3.connect(self.config["DB_PATH"])) as db:
            game_id = db.execute("SELECT id FROM games").fetchone()[0]
        deleted = self.client.post("/admin/delete", data={"csrf_token": self.csrf, "game_id": game_id, "confirm": "BORRAR"})
        self.assertEqual(deleted.status_code, 302)
        self.assertIsNone(self.client.get("/api/state").json["game"])
        with closing(sqlite3.connect(self.config["DB_PATH"])) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM games").fetchone()[0], 0)

    def test_ten_simultaneous_independent_players(self):
        def play(number):
            client = self.app.test_client()
            token = client.get("/api/state").json["csrf"]
            started = self.post("/api/start", {"nickname": "Jugador_" + str(number)}, client, token)
            self.assertEqual(started.status_code, 201)
            for room, answer in [(0, next(iter(ROOMS[0]["answers"]))), (1, next(iter(ROOMS[1]["answers"])))]:
                response = self.post("/api/answer", {"room": room, "answer": answer}, client, token)
                self.assertEqual(response.status_code, 200)
            return client.get("/api/state").json["game"]["nickname"]
        with ThreadPoolExecutor(max_workers=10) as pool:
            names = list(pool.map(play, range(10)))
        self.assertEqual(len(set(names)), 10)
        with closing(sqlite3.connect(self.config["DB_PATH"])) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM games WHERE room=2").fetchone()[0], 10)

    def test_new_puzzles_reject_incorrect_moves(self):
        for index, wrong in enumerate([
            'A,B,C,D', 'c>s,n>g,g>f,f>n',
            'public=22,80,8010|private=3306', '5,3,0,0,12,5',
        ]):
            self.assertFalse(check_answer(index, wrong))
            self.assertTrue(check_answer(index, next(iter(ROOMS[index]['answers']))))

    def test_deadlock_replays_moves_without_trusting_client(self):
        for route in ['rB,nA,xA,dB,nB,xB', 'rA,dB,xB,dA,nA,xA',
                      'rA,rB,dA,nA,xA,nB,dB,xB']:
            self.assertTrue(check_answer(4, route))
        for route in ['xA,xB', 'nA,xA,dB,nB,xB', 'won',
                      'rB,nA,xA,dA,nA,xA', 'rB,nA,xA', 'rB,nA,xA,xB']:
            self.assertFalse(check_answer(4, route))


    def test_cooldown_and_admin_login_limit(self):
        self.start()
        self.app.config["ANSWER_COOLDOWN"] = 10
        self.assertEqual(self.post("/api/answer", {"room": 0, "answer": "000"}).status_code, 200)
        self.assertEqual(self.post("/api/answer", {"room": 0, "answer": next(iter(ROOMS[0]["answers"]))}).status_code, 429)
        for _ in range(5):
            result = self.client.post("/admin/login", data={"csrf_token": self.csrf, "password": "incorrecta"})
            self.assertEqual(result.status_code, 401)
        self.assertEqual(self.login_admin().status_code, 429)


if __name__ == "__main__":
    unittest.main(verbosity=2)
