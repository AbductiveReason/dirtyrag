"""All SQL queries as functions. Parameterized, no string formatting."""


import sqlite3

from state.models import Player, Progress, Submission


def get_or_create_player(db: sqlite3.Connection, name: str = "anonymous") -> Player:
    row = db.execute(
        "SELECT id, name, created_at FROM players WHERE name = ?", (name,)
    ).fetchone()
    if row:
        return Player(id=row["id"], name=row["name"], created_at=row["created_at"])
    db.execute("INSERT INTO players (name) VALUES (?)", (name,))
    db.commit()
    row = db.execute(
        "SELECT id, name, created_at FROM players WHERE name = ?", (name,)
    ).fetchone()
    return Player(id=row["id"], name=row["name"], created_at=row["created_at"])


def record_submission(
    db: sqlite3.Connection,
    player_id: str,
    level: int,
    flag: str,
    correct: bool,
) -> None:
    db.execute(
        "INSERT INTO submissions (player_id, level, flag, correct) VALUES (?, ?, ?, ?)",
        (player_id, level, flag, int(correct)),
    )
    db.commit()


def get_progress(db: sqlite3.Connection, player_id: str) -> dict[int, bool]:
    rows = db.execute(
        "SELECT level, completed FROM progress WHERE player_id = ?", (player_id,)
    ).fetchall()
    return {row["level"]: bool(row["completed"]) for row in rows}


def mark_completed(db: sqlite3.Connection, player_id: str, level: int) -> None:
    db.execute(
        "INSERT OR REPLACE INTO progress (player_id, level, completed, completed_at) "
        "VALUES (?, ?, 1, datetime('now'))",
        (player_id, level),
    )
    db.commit()


def reveal_hint(
    db: sqlite3.Connection, player_id: str, level: int, hint_index: int
) -> None:
    db.execute(
        "INSERT OR IGNORE INTO hints_used (player_id, level, hint_index) VALUES (?, ?, ?)",
        (player_id, level, hint_index),
    )
    db.commit()


def get_revealed_hints(
    db: sqlite3.Connection, player_id: str, level: int
) -> list[int]:
    rows = db.execute(
        "SELECT hint_index FROM hints_used WHERE player_id = ? AND level = ? ORDER BY hint_index",
        (player_id, level),
    ).fetchall()
    return [row["hint_index"] for row in rows]


def get_submissions(
    db: sqlite3.Connection, player_id: str, level: int | None = None
) -> list[Submission]:
    if level is not None:
        rows = db.execute(
            "SELECT * FROM submissions WHERE player_id = ? AND level = ? ORDER BY submitted_at DESC",
            (player_id, level),
        ).fetchall()
    else:
        rows = db.execute(
            "SELECT * FROM submissions WHERE player_id = ? ORDER BY submitted_at DESC",
            (player_id,),
        ).fetchall()
    return [
        Submission(
            id=r["id"],
            player_id=r["player_id"],
            level=r["level"],
            flag=r["flag"],
            correct=bool(r["correct"]),
            submitted_at=r["submitted_at"],
        )
        for r in rows
    ]


def count_correct_flags(
    db: sqlite3.Connection, player_id: str, level: int
) -> int:
    row = db.execute(
        "SELECT COUNT(DISTINCT flag) as cnt FROM submissions WHERE player_id = ? AND level = ? AND correct = 1",
        (player_id, level),
    ).fetchone()
    return row["cnt"] if row else 0


def reset_level_state(
    db: sqlite3.Connection, player_id: str, level: int
) -> None:
    db.execute(
        "DELETE FROM submissions WHERE player_id = ? AND level = ?",
        (player_id, level),
    )
    db.execute(
        "DELETE FROM progress WHERE player_id = ? AND level = ?",
        (player_id, level),
    )
    db.execute(
        "DELETE FROM hints_used WHERE player_id = ? AND level = ?",
        (player_id, level),
    )
    db.commit()
