"""Lógica del juego: inicio de partida, estado, respuestas, pistas y reinicio."""
import re
import secrets
import sqlite3
from datetime import timedelta

import models
from services import rooms as room_defs
from services.errors import GameError

NICKNAME_RE = re.compile(r"^[A-Za-z0-9ÁÉÍÓÚÜÑáéíóúüñ_.\- ]{3,16}$")
MAX_ANSWER_LENGTH = 200


# --------------------------------------------------------------------------
# Apodos
# --------------------------------------------------------------------------
def clean_nickname(raw):
    if not isinstance(raw, str):
        raise GameError(400, "El apodo no es válido.")
    nickname = " ".join(raw.strip().split())
    if not NICKNAME_RE.match(nickname):
        raise GameError(
            400,
            "El apodo debe tener entre 3 y 16 caracteres. Usa letras, números, espacios, punto, guion o guion bajo.",
        )
    return nickname


def nickname_key(nickname):
    return nickname.casefold()


# --------------------------------------------------------------------------
# Carga de sesión
# --------------------------------------------------------------------------
def _player_dict(row):
    return {
        "id": row["id"],
        "nickname": row["nickname"],
        "created_at": row["created_at"],
    }


def _game_dict(row):
    return {
        "id": row["id"],
        "player_id": row["player_id"],
        "status": row["status"],
        "current_room": row["current_room"],
        "score": row["score"],
        "hints_used": row["hints_used"],
        "errors": row["errors"],
        "started_at": row["started_at"],
        "expires_at": row["expires_at"],
        "finished_at": row["finished_at"],
        "duration_seconds": row["duration_seconds"],
    }


def load_session_game(conn, token, game_id):
    """Devuelve (player, game) si el token y la partida son válidos; si no, None."""
    if not token or not isinstance(token, str) or not isinstance(game_id, int):
        return None
    player_row = models.get_player_by_token(conn, token)
    if player_row is None:
        return None
    game_row = models.get_game_for_player(conn, game_id, player_row["id"])
    if game_row is None:
        return None
    return _player_dict(player_row), _game_dict(game_row)


# --------------------------------------------------------------------------
# Inicio y reinicio
# --------------------------------------------------------------------------
def start_game(conn, raw_nickname, duration_seconds):
    nickname = clean_nickname(raw_nickname)
    key = nickname_key(nickname)
    if models.get_player_by_nickname_key(conn, key) is not None:
        raise GameError(409, "Ese apodo ya está en uso. Elige otro.", code="nickname_taken")

    token = secrets.token_urlsafe(32)
    now = models.utc_now()
    try:
        player_id = models.create_player(conn, nickname, key, token, models.to_iso(now))
        game_id = models.create_game(
            conn,
            player_id,
            models.to_iso(now),
            models.to_iso(now + timedelta(seconds=duration_seconds)),
        )
        conn.commit()
    except sqlite3.IntegrityError:
        conn.rollback()
        raise GameError(409, "Ese apodo ya está en uso. Elige otro.", code="nickname_taken")
    return {"token": token, "game_id": game_id}


def restart_game(conn, player, game, duration_seconds):
    """Crea una partida nueva para el mismo jugador si la anterior ya terminó."""
    if refresh_expiry(conn, game)["status"] == "active":
        raise GameError(409, "Tu partida actual sigue en curso.", code="active")
    now = models.utc_now()
    game_id = models.create_game(
        conn,
        player["id"],
        models.to_iso(now),
        models.to_iso(now + timedelta(seconds=duration_seconds)),
    )
    conn.commit()
    return game_id


# --------------------------------------------------------------------------
# Temporizador
# --------------------------------------------------------------------------
def refresh_expiry(conn, game, commit=True):
    """Marca la partida como expirada si el temporizador llegó a cero."""
    if game["status"] != "active":
        return game
    now = models.utc_now()
    expires_at = models.from_iso(game["expires_at"])
    if now < expires_at:
        return game
    started_at = models.from_iso(game["started_at"])
    duration = max(0, int((expires_at - started_at).total_seconds()))
    fields = {
        "status": "expired",
        "finished_at": models.to_iso(expires_at),
        "duration_seconds": duration,
        "last_seen_at": models.to_iso(now),
    }
    models.update_game(conn, game["id"], fields)
    if commit:
        conn.commit()
    game.update(fields)
    return game


# --------------------------------------------------------------------------
# Ranking
# --------------------------------------------------------------------------
def get_ranking(conn, limit=10):
    rows = models.list_best_completed_games(conn, limit)
    ranking = []
    for position, row in enumerate(rows, start=1):
        ranking.append(
            {
                "position": position,
                "nickname": row["nickname"],
                "score": row["score"],
                "rooms_solved": row["current_room"],
                "duration_seconds": row["duration_seconds"] or 0,
                "hints_used": row["hints_used"],
                "errors": row["errors"],
                "finished_at": row["finished_at"],
            }
        )
    return ranking


def compute_rank(conn, player_id):
    """Posición del mejor resultado completado del jugador en el ranking global."""
    rows = models.list_best_completed_games(conn)
    for position, row in enumerate(rows, start=1):
        if row["player_id"] == player_id:
            return position
    return None


# --------------------------------------------------------------------------
# Estado completo de la partida (persistencia de progreso)
# --------------------------------------------------------------------------
def build_state(conn, player, game, commit=True):
    refresh_expiry(conn, game, commit=commit)
    now = models.utc_now()
    progress_rows = {row["room_id"]: row for row in models.get_progress_rows(conn, game["id"])}
    solved_count = game["current_room"]
    active = game["status"] == "active"

    rooms_state = []
    for room in room_defs.ROOMS:
        row = progress_rows.get(room["id"])
        solved = bool(row["solved"]) if row else room["id"] <= solved_count
        if solved:
            status = "solved"
        elif active and room["id"] == solved_count + 1:
            status = "current"
        else:
            status = "locked"
        rooms_state.append(
            {
                "id": room["id"],
                "title": room["title"],
                "theme": room["theme"],
                "points": room["points"],
                "hint_penalty": room["hint_penalty"],
                "status": status,
                "solved": solved,
                "hint_used": bool(row["hint_used"]) if row else False,
                "errors": int(row["errors"]) if row else 0,
                "points_awarded": int(row["points_awarded"]) if row else 0,
            }
        )

    current = None
    if active and solved_count < room_defs.TOTAL_ROOMS:
        current_room = room_defs.get_room(solved_count + 1)
        current = room_defs.public_room(current_room)
        row = progress_rows.get(current_room["id"])
        hint_used = bool(row["hint_used"]) if row else False
        current.update(
            {
                "hint_used": hint_used,
                "errors": int(row["errors"]) if row else 0,
                "points_awarded": int(row["points_awarded"]) if row else 0,
            }
        )
        # La pista solo se envía al cliente cuando ya fue revelada.
        if hint_used:
            current["hint"] = current_room["hint"]

    expires_at = models.from_iso(game["expires_at"])
    remaining = max(0, int((expires_at - now).total_seconds())) if active else 0

    return {
        "server_time": models.to_iso(now),
        "remaining_seconds": remaining,
        "player": {"nickname": player["nickname"]},
        "game": {
            "id": game["id"],
            "status": game["status"],
            "score": game["score"],
            "max_score": room_defs.MAX_SCORE,
            "rooms_solved": solved_count,
            "total_rooms": room_defs.TOTAL_ROOMS,
            "next_room_id": (solved_count + 1) if active and solved_count < room_defs.TOTAL_ROOMS else None,
            "hints_used": game["hints_used"],
            "errors": game["errors"],
            "started_at": game["started_at"],
            "expires_at": game["expires_at"],
            "finished_at": game["finished_at"],
            "duration_seconds": game["duration_seconds"],
            "progress_percent": round((solved_count / room_defs.TOTAL_ROOMS) * 100),
        },
        "rooms": rooms_state,
        "current": current,
        "rank": compute_rank(conn, player["id"]) if game["status"] == "completed" else None,
    }


# --------------------------------------------------------------------------
# Respuestas (validación SIEMPRE en el servidor)
# --------------------------------------------------------------------------
def _parse_room_id(value):
    if isinstance(value, bool):
        raise GameError(400, "Sala no válida.")
    try:
        room_id = int(value)
    except (TypeError, ValueError):
        raise GameError(400, "Sala no válida.")
    return room_id


def submit_answer(conn, player, game, raw_room_id, raw_answer, duration_seconds):
    room_id = _parse_room_id(raw_room_id)
    if not isinstance(raw_answer, str):
        raise GameError(400, "La respuesta no es válida.")
    answer = raw_answer.strip()
    if len(answer) > MAX_ANSWER_LENGTH:
        raise GameError(400, "La respuesta es demasiado larga.")
    if not answer:
        raise GameError(400, "Escribe una respuesta antes de comprobar.")

    refresh_expiry(conn, game)
    if game["status"] == "expired":
        raise GameError(409, "El tiempo se agotó. La partida ha terminado.", code="expired")
    if game["status"] == "completed":
        raise GameError(409, "La partida ya está completada.", code="completed")

    expected_room = game["current_room"] + 1
    if 1 <= room_id < expected_room:
        raise GameError(409, "Ya resolviste esa sala. Avanza a la siguiente.", code="already_solved")
    if room_id != expected_room:
        raise GameError(403, "Esa sala está bloqueada. Resuelve primero la sala actual.", code="locked")
    room = room_defs.get_room(room_id)
    if room is None:
        raise GameError(404, "La sala no existe.")

    now = models.utc_now()
    now_iso = models.to_iso(now)
    models.ensure_progress(conn, game["id"], room_id)
    row = models.get_progress(conn, game["id"], room_id)

    if not room_defs.validate_answer(room, answer):
        new_errors = int(row["errors"]) + 1
        models.update_progress(conn, game["id"], room_id, {"errors": new_errors})
        game["errors"] += 1
        models.update_game(
            conn,
            game["id"],
            {"errors": game["errors"], "last_seen_at": now_iso},
        )
        conn.commit()
        state = build_state(conn, player, game, commit=False)
        return {
            "correct": False,
            "message": "Respuesta incorrecta. El sistema registró un fallo. Revisa los datos y vuelve a intentarlo.",
            "points_awarded": 0,
            "hint_penalty_applied": 0,
            "state": state,
        }

    hint_used = bool(row["hint_used"])
    penalty = room["hint_penalty"] if hint_used else 0
    awarded = max(0, room["points"] - penalty)

    solved_count = game["current_room"] + 1
    fields = {
        "current_room": solved_count,
        "last_seen_at": now_iso,
    }
    if solved_count >= room_defs.TOTAL_ROOMS:
        started_at = models.from_iso(game["started_at"])
        elapsed = max(1, int((now - started_at).total_seconds()))
        fields.update(
            {
                "status": "completed",
                "finished_at": now_iso,
                "duration_seconds": min(elapsed, duration_seconds),
            }
        )

    models.update_progress(
        conn,
        game["id"],
        room_id,
        {
            "solved": 1,
            "points_awarded": awarded,
            "solved_at": now_iso,
        },
    )
    game.update(fields)
    game["score"] = models.sum_points(conn, game["id"])
    fields["score"] = game["score"]
    models.update_game(conn, game["id"], fields)
    conn.commit()

    state = build_state(conn, player, game, commit=False)
    if state["game"]["status"] == "completed":
        message = f"¡Correcto! Has superado la última sala. +{awarded} puntos."
    else:
        message = f"¡Correcto! Sala desbloqueada. +{awarded} puntos."
    return {
        "correct": True,
        "message": message,
        "points_awarded": awarded,
        "hint_penalty_applied": penalty,
        "solved_room_id": room_id,
        "state": state,
    }


# --------------------------------------------------------------------------
# Pistas (opcionales, restan puntos al resolver la sala)
# --------------------------------------------------------------------------
def use_hint(conn, player, game, raw_room_id):
    room_id = _parse_room_id(raw_room_id)
    refresh_expiry(conn, game)
    if game["status"] == "expired":
        raise GameError(409, "El tiempo se agotó. La partida ha terminado.", code="expired")
    if game["status"] == "completed":
        raise GameError(409, "La partida ya está completada.", code="completed")

    expected_room = game["current_room"] + 1
    if 1 <= room_id < expected_room:
        raise GameError(409, "Ya resolviste esa sala.", code="already_solved")
    if room_id != expected_room:
        raise GameError(403, "Solo puedes pedir pistas de la sala actual.", code="locked")
    room = room_defs.get_room(room_id)
    if room is None:
        raise GameError(404, "La sala no existe.")

    models.ensure_progress(conn, game["id"], room_id)
    row = models.get_progress(conn, game["id"], room_id)
    already_used = bool(row["hint_used"])
    if not already_used:
        now_iso = models.to_iso(models.utc_now())
        models.update_progress(conn, game["id"], room_id, {"hint_used": 1})
        game["hints_used"] += 1
        models.update_game(
            conn,
            game["id"],
            {"hints_used": game["hints_used"], "last_seen_at": now_iso},
        )
        conn.commit()

    state = build_state(conn, player, game, commit=False)
    if already_used:
        message = "Esta sala ya tenía la pista revelada."
    else:
        message = f"Pista revelada. Esta sala restará {room['hint_penalty']} puntos al resolverla."
    return {"hint": room["hint"], "new": not already_used, "message": message, "state": state}
