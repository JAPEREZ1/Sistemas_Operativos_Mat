"""Capa de acceso a datos (SQLite).

Todas las consultas usan parámetros (?) para evitar inyección SQL.
La única interpolación dinámica usa una lista blanca de columnas.
"""
from datetime import datetime, timezone

GAME_UPDATABLE_FIELDS = {
    "status",
    "current_room",
    "score",
    "hints_used",
    "errors",
    "expires_at",
    "finished_at",
    "duration_seconds",
    "last_seen_at",
}


# --------------------------------------------------------------------------
# Fechas (siempre en UTC, formato ISO 8601)
# --------------------------------------------------------------------------
def utc_now():
    return datetime.now(timezone.utc)


def to_iso(dt):
    return dt.astimezone(timezone.utc).isoformat(timespec="seconds")


def from_iso(value):
    if not value:
        return None
    dt = datetime.fromisoformat(value)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


# --------------------------------------------------------------------------
# Jugadores
# --------------------------------------------------------------------------
def get_player_by_token(conn, token):
    return conn.execute(
        "SELECT * FROM players WHERE token = ?", (token,)
    ).fetchone()


def get_player_by_nickname_key(conn, nickname_key):
    return conn.execute(
        "SELECT * FROM players WHERE nickname_key = ?", (nickname_key,)
    ).fetchone()


def create_player(conn, nickname, nickname_key, token, created_at):
    cur = conn.execute(
        "INSERT INTO players (nickname, nickname_key, token, created_at) "
        "VALUES (?, ?, ?, ?)",
        (nickname, nickname_key, token, created_at),
    )
    return cur.lastrowid


def delete_player(conn, player_id):
    conn.execute("DELETE FROM players WHERE id = ?", (player_id,))


def count_players(conn):
    return conn.execute("SELECT COUNT(*) AS n FROM players").fetchone()["n"]


# --------------------------------------------------------------------------
# Partidas
# --------------------------------------------------------------------------
def create_game(conn, player_id, started_at, expires_at):
    cur = conn.execute(
        "INSERT INTO games (player_id, status, started_at, expires_at, last_seen_at) "
        "VALUES (?, 'active', ?, ?, ?)",
        (player_id, started_at, expires_at, started_at),
    )
    return cur.lastrowid


def get_game(conn, game_id):
    return conn.execute("SELECT * FROM games WHERE id = ?", (game_id,)).fetchone()


def get_game_for_player(conn, game_id, player_id):
    return conn.execute(
        "SELECT * FROM games WHERE id = ? AND player_id = ?", (game_id, player_id)
    ).fetchone()


def update_game(conn, game_id, fields):
    columns = [key for key in fields if key in GAME_UPDATABLE_FIELDS]
    if not columns:
        return
    assignments = ", ".join(f"{col} = ?" for col in columns)
    values = [fields[col] for col in columns] + [game_id]
    conn.execute(f"UPDATE games SET {assignments} WHERE id = ?", values)


def delete_game(conn, game_id):
    conn.execute("DELETE FROM games WHERE id = ?", (game_id,))


def count_games_for_player(conn, player_id):
    return conn.execute(
        "SELECT COUNT(*) AS n FROM games WHERE player_id = ?", (player_id,)
    ).fetchone()["n"]


def list_games_with_players(conn):
    return conn.execute(
        "SELECT g.*, p.nickname FROM games g "
        "JOIN players p ON p.id = g.player_id "
        "ORDER BY g.id DESC"
    ).fetchall()


# --------------------------------------------------------------------------
# Progreso por sala
# --------------------------------------------------------------------------
def get_progress_rows(conn, game_id):
    return conn.execute(
        "SELECT * FROM room_progress WHERE game_id = ? ORDER BY room_id", (game_id,)
    ).fetchall()


def get_progress(conn, game_id, room_id):
    return conn.execute(
        "SELECT * FROM room_progress WHERE game_id = ? AND room_id = ?",
        (game_id, room_id),
    ).fetchone()


def ensure_progress(conn, game_id, room_id):
    conn.execute(
        "INSERT OR IGNORE INTO room_progress (game_id, room_id) VALUES (?, ?)",
        (game_id, room_id),
    )


def update_progress(conn, game_id, room_id, fields):
    allowed = {"hint_used", "errors", "solved", "points_awarded", "solved_at"}
    columns = [key for key in fields if key in allowed]
    if not columns:
        return
    assignments = ", ".join(f"{col} = ?" for col in columns)
    values = [fields[col] for col in columns] + [game_id, room_id]
    conn.execute(
        f"UPDATE room_progress SET {assignments} WHERE game_id = ? AND room_id = ?",
        values,
    )


def sum_points(conn, game_id):
    row = conn.execute(
        "SELECT COALESCE(SUM(points_awarded), 0) AS total "
        "FROM room_progress WHERE game_id = ?",
        (game_id,),
    ).fetchone()
    return int(row["total"])


def list_progress_for_all_games(conn):
    return conn.execute(
        "SELECT * FROM room_progress ORDER BY game_id, room_id"
    ).fetchall()


# --------------------------------------------------------------------------
# Ranking
# --------------------------------------------------------------------------
_BEST_GAME_PER_PLAYER = """
SELECT g.id, g.player_id, g.score, g.duration_seconds, g.hints_used, g.errors,
       g.finished_at, g.current_room, p.nickname
FROM games g
JOIN players p ON p.id = g.player_id
WHERE g.status = 'completed'
  AND g.id = (
      SELECT g2.id FROM games g2
      WHERE g2.player_id = g.player_id AND g2.status = 'completed'
      ORDER BY g2.score DESC, g2.duration_seconds ASC, g2.finished_at ASC, g2.id ASC
      LIMIT 1
  )
ORDER BY g.score DESC, g.duration_seconds ASC, g.finished_at ASC, g.id ASC
"""


def list_best_completed_games(conn, limit=None):
    sql = _BEST_GAME_PER_PLAYER
    params = ()
    if limit is not None:
        sql += " LIMIT ?"
        params = (int(limit),)
    return conn.execute(sql, params).fetchall()
