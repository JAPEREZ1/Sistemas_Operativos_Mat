"""Pruebas unitarias de los validadores de respuestas (servidor).

Ejecutar:
    python -m unittest discover -s tests -v
    (o)  python tests/test_validators.py
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from services import rooms as R  # noqa: E402


class TestRoomDefinitions(unittest.TestCase):
    def test_five_rooms_and_scores(self):
        self.assertEqual(R.TOTAL_ROOMS, 5)
        self.assertEqual([room["id"] for room in R.ROOMS], [1, 2, 3, 4, 5])
        self.assertEqual(R.MAX_SCORE, 600)

    def test_public_room_hides_secrets(self):
        for room in R.ROOMS:
            public = R.public_room(room)
            for secret in ("answers", "hint", "validator", "answer_number", "answer_octal"):
                self.assertNotIn(secret, public, f"Sala {room['id']} expone {secret}")
            self.assertIn("story", public)
            self.assertIn("mission", public)
            self.assertIn("clue", public)


class TestRoom1Procesos(unittest.TestCase):
    room = R.get_room(1)

    def test_valid_commands(self):
        for answer in [
            "kill -9 812",
            "KILL -9 812",
            "  kill   -9   812  ",
            "kill -SIGKILL 812",
            "kill -s 9 812",
            "kill -s SIGKILL 812",
            "kill -9 812;",
            "pkill -9 loop.sh",
            "killall -9 loop.sh",
        ]:
            self.assertTrue(R.validate_answer(self.room, answer), f"Debería aceptar: {answer!r}")

    def test_invalid_commands(self):
        for answer in [
            "kill 812",
            "kill -15 812",
            "kill -9 813",
            "kill -9",
            "kill -9 8120",
            "matar 812",
            "",
            "   ",
            "kill -9 812 && echo hola",
            "x" * 201,
        ]:
            self.assertFalse(R.validate_answer(self.room, answer), f"No debería aceptar: {answer!r}")


class TestRoom2Memoria(unittest.TestCase):
    room = R.get_room(2)

    def test_valid_numbers(self):
        for answer in ["788", " 788 ", "788 bytes", "788bytes", "0788", "788 B"]:
            self.assertTrue(R.validate_answer(self.room, answer), f"Debería aceptar: {answer!r}")

    def test_invalid_numbers(self):
        for answer in ["787", "7880", "788.5", "788,0", "-788", "abc", "dirección 788", ""]:
            self.assertFalse(R.validate_answer(self.room, answer), f"No debería aceptar: {answer!r}")


class TestRoom3Banquero(unittest.TestCase):
    room = R.get_room(3)

    def test_any_safe_sequence_is_valid(self):
        for answer in [
            "P1, P3, P4, P2, P0",
            "P1 P3 P4 P2 P0",
            "p1, p3, p0, p2, p4",
            "P1 -> P3 -> P0 -> P4 -> P2",
            "P1;P3;P4;P0;P2",
        ]:
            self.assertTrue(R.validate_answer(self.room, answer), f"Debería aceptar: {answer!r}")

    def test_unsafe_or_incomplete_sequences_are_rejected(self):
        for answer in [
            "P0, P1, P2, P3, P4",   # P0 no puede ejecutarse primero
            "P4, P3, P2, P1, P0",   # P4 no puede ejecutarse primero
            "P1, P3, P4, P2",       # incompleta
            "P1, P3, P4, P2, P2",   # repetida
            "P1, P2, P3, P4, P0",   # tras P1, P2 necesita (6,0,0) y hay (5,3,2)
            "P1, P3, P4, P0, P3",   # repetida
            "P1 P3 P4 P2 P5",       # proceso inexistente
            "hola",
            "",
        ]:
            self.assertFalse(R.validate_answer(self.room, answer), f"No debería aceptar: {answer!r}")


class TestRoom4Permisos(unittest.TestCase):
    room = R.get_room(4)

    def test_valid_octal(self):
        for answer in ["750", "0750", " 750 ", "7 5 0"]:
            self.assertTrue(R.validate_answer(self.room, answer), f"Debería aceptar: {answer!r}")

    def test_invalid_octal(self):
        for answer in ["755", "775", "75", "7500", "780", "abc", "rwxr-x---", "0o750", ""]:
            self.assertFalse(R.validate_answer(self.room, answer), f"No debería aceptar: {answer!r}")


class TestRoom5Systemctl(unittest.TestCase):
    room = R.get_room(5)

    def test_valid_commands(self):
        for answer in [
            "systemctl enable --now escape-gate",
            "systemctl enable --now escape-gate.service",
            "sudo systemctl enable --now escape-gate",
            "systemctl --now enable escape-gate",
            "systemctl start escape-gate && systemctl enable escape-gate",
            "systemctl enable escape-gate; systemctl start escape-gate",
            "systemctl enable escape-gate.service && systemctl start escape-gate.service",
            "SYSTEMCTL START ESCAPE-GATE && SYSTEMCTL ENABLE ESCAPE-GATE",
        ]:
            self.assertTrue(R.validate_answer(self.room, answer), f"Debería aceptar: {answer!r}")

    def test_invalid_commands(self):
        for answer in [
            "systemctl start escape-gate",
            "systemctl enable escape-gate",
            "systemctl restart escape-gate",
            "systemctl disable --now escape-gate",
            "systemctl enable --now otro-servicio",
            "systemctl stop escape-gate && systemctl enable escape-gate",
            "systemctl mask escape-gate",
            "service escape-gate start",
            "escape-gate",
            "",
        ]:
            self.assertFalse(R.validate_answer(self.room, answer), f"No debería aceptar: {answer!r}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
