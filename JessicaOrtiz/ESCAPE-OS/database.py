"""Conexión y esquema de la base de datos SQLite."""
import sqlite3
from pathlib import Path

from flask import current_app, g

SCHEMA = """
CREATE TABLE IF NOT EXISTS players (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    nickname     TEXT    NOT NULL,
    nickname_key TEXT    NOT NULL UNIQUE,
    token        TEXT    NOT NULL UNIQUE,
    created_at   TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS games (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    player_id        INTEGER NOT NULL REFERENCES players(id) ON DELETE CASCADE,
    status           TEXT    NOT NULL DEFAULT 'active'
                             CHECK (status IN ('active', 'completed', 'expired')),
    current_room     INTEGER NOT NULL DEFAULT 0,
    score            INTEGER NOT NULL DEFAULT 0,
    hints_used       INTEGER NOT NULL DEFAULT 0,
    errors           INTEGER NOT NULL DEFAULT 0,
    started_at       TEXT    NOT NULL,
    expires_at       TEXT    NOT NULL,
    finished_at      TEXT,
    duration_seconds INTEGER,
    last_seen_at     TEXT    NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_games_player ON games(player_id);
CREATE INDEX IF NOT EXISTS idx_games_status ON games(status);

CREATE TABLE IF NOT EXISTS room_progress (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    game_id        INTEGER NOT NULL REFERENCES games(id) ON DELETE CASCADE,
    room_id        INTEGER NOT NULL,
    hint_used      INTEGER NOT NULL DEFAULT 0,
    errors         INTEGER NOT NULL DEFAULT 0,
    solved         INTEGER NOT NULL DEFAULT 0,
    points_awarded INTEGER NOT NULL DEFAULT 0,
    solved_at      TEXT,
    UNIQUE (game_id, room_id)
);

CREATE INDEX IF NOT EXISTS idx_room_progress_game ON room_progress(game_id);
"""


def connect(database_path):
    """Abre una conexión SQLite configurada de forma segura."""
    path = Path(database_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 15000")
    # WAL permite lecturas concurrentes mientras hay una escritura en curso.
    # synchronous=NORMAL es seguro en WAL y reduce los bloqueos con 10 jugadores.
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA synchronous = NORMAL")
    return conn


def get_db():
    """Devuelve la conexión de la petición actual."""
    if "db" not in g:
        g.db = connect(current_app.config["DATABASE_PATH"])
    return g.db


def close_db(_exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_schema(database_path):
    """Crea las tablas si no existen y activa el modo WAL."""
    conn = connect(database_path)
    try:
        conn.execute("PRAGMA journal_mode = WAL")
        conn.execute("PRAGMA synchronous = NORMAL")
        conn.executescript(SCHEMA)
        conn.commit()
    finally:
        conn.close()


def init_app(app):
    init_schema(app.config["DATABASE_PATH"])
    app.teardown_appcontext(close_db)
