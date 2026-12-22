"""Servicios del panel administrativo: estadísticas, listado, borrado y CSV."""
import csv
import io
from urllib.parse import quote

import models
from services import rooms as room_defs

STATUS_LABELS = {"active": "Activa", "completed": "Completada", "expired": "Expirada"}


def format_duration(seconds):
    if seconds is None:
        return ""
    seconds = int(seconds)
    minutes, secs = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    if hours:
        return f"{hours}h {minutes:02d}m {secs:02d}s"
    return f"{minutes}m {secs:02d}s"


def _game_entry(game_row, progress_by_room, now):
    game = dict(game_row)
    entries = []
    solved_count = 0
    for room in room_defs.ROOMS:
        row = progress_by_room.get(room["id"])
        solved = bool(row["solved"]) if row else False
        if solved:
            solved_count += 1
        entries.append(
            {
                "room_id": room["id"],
                "title": room["title"],
                "points": room["points"],
                "hint_penalty": room["hint_penalty"],
                "solved": solved,
                "hint_used": bool(row["hint_used"]) if row else False,
                "errors": int(row["errors"]) if row else 0,
                "points_awarded": int(row["points_awarded"]) if row else 0,
                "solved_at": row["solved_at"] if row else None,
            }
        )

    remaining = 0
    if game["status"] == "active":
        expires_at = models.from_iso(game["expires_at"])
        remaining = max(0, int((expires_at - now).total_seconds()))

    return {
        "id": game["id"],
        "player_id": game["player_id"],
        "nickname": game["nickname"],
        "status": game["status"],
        "status_label": STATUS_LABELS.get(game["status"], game["status"]),
        "score": game["score"],
        "max_score": room_defs.MAX_SCORE,
        "rooms_solved": solved_count,
        "total_rooms": room_defs.TOTAL_ROOMS,
        "hints_used": game["hints_used"],
        "errors": game["errors"],
        "started_at": game["started_at"],
        "expires_at": game["expires_at"],
        "finished_at": game["finished_at"],
        "duration_seconds": game["duration_seconds"],
        "remaining_seconds": remaining,
        "rooms": entries,
    }


def build_overview(conn):
    now = models.utc_now()
    progress_map = {}
    for row in models.list_progress_for_all_games(conn):
        progress_map.setdefault(row["game_id"], {})[row["room_id"]] = row

    games = []
    for game_row in models.list_games_with_players(conn):
        games.append(_game_entry(game_row, progress_map.get(game_row["id"], {}), now))

    completed = [g for g in games if g["status"] == "completed"]
    avg_score = round(sum(g["score"] for g in completed) / len(completed), 1) if completed else 0
    avg_duration = (
        round(sum(g["duration_seconds"] or 0 for g in completed) / len(completed)) if completed else 0
    )

    stats = {
        "total_players": models.count_players(conn),
        "total_games": len(games),
        "completed": len(completed),
        "active": sum(1 for g in games if g["status"] == "active"),
        "expired": sum(1 for g in games if g["status"] == "expired"),
        "total_errors": sum(g["errors"] for g in games),
        "total_hints": sum(g["hints_used"] for g in games),
        "avg_score": avg_score,
        "avg_duration_seconds": avg_duration,
        "best_score": max((g["score"] for g in completed), default=0),
        "max_score": room_defs.MAX_SCORE,
    }

    return {
        "generated_at": models.to_iso(now),
        "stats": stats,
        "games": games,
        "rooms": [room_defs.room_summary(room) for room in room_defs.ROOMS],
    }


def delete_game(conn, game_id):
    game = models.get_game(conn, game_id)
    if game is None:
        return False
    player_id = game["player_id"]
    models.delete_game(conn, game_id)
    # Si el jugador ya no tiene partidas, se elimina también su registro
    # para liberar el apodo.
    if models.count_games_for_player(conn, player_id) == 0:
        models.delete_player(conn, player_id)
    conn.commit()
    return True


# --------------------------------------------------------------------------
# Exportación CSV
# --------------------------------------------------------------------------
CSV_HEADERS = [
    "id_partida",
    "apodo",
    "estado",
    "puntuacion",
    "puntuacion_maxima",
    "salas_completadas",
    "total_salas",
    "errores",
    "pistas",
    "tiempo_segundos",
    "tiempo_formateado",
    "inicio_utc",
    "fin_utc",
]
for _room in room_defs.ROOMS:
    CSV_HEADERS += [
        f"sala{_room['id']}_estado",
        f"sala{_room['id']}_puntos",
        f"sala{_room['id']}_errores",
        f"sala{_room['id']}_pista",
    ]


def build_csv(conn):
    overview = build_overview(conn)
    buffer = io.StringIO()
    buffer.write("\ufeff")  # BOM UTF-8 para que Excel reconozca los acentos
    writer = csv.writer(buffer, delimiter=";", lineterminator="\r\n", quoting=csv.QUOTE_MINIMAL)
    writer.writerow(CSV_HEADERS)

    for game in sorted(overview["games"], key=lambda g: g["id"]):
        row = [
            game["id"],
            game["nickname"],
            game["status_label"],
            game["score"],
            game["max_score"],
            game["rooms_solved"],
            game["total_rooms"],
            game["errors"],
            game["hints_used"],
            game["duration_seconds"] if game["duration_seconds"] is not None else "",
            format_duration(game["duration_seconds"]),
            game["started_at"],
            game["finished_at"] or "",
        ]
        for room in game["rooms"]:
            row += [
                "Resuelta" if room["solved"] else "Pendiente",
                room["points_awarded"],
                room["errors"],
                "Sí" if room["hint_used"] else "No",
            ]
        writer.writerow(row)

    return buffer.getvalue(), len(overview["games"])


def csv_download_headers(filename):
    return {
        "Content-Type": "text/csv; charset=utf-8",
        "Content-Disposition": f"attachment; filename=\"{filename}\"; filename*=UTF-8''{quote(filename)}",
        "Cache-Control": "no-store",
    }
