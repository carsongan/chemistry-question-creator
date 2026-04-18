import json
import secrets
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "questions.db"


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db():
    with get_conn() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS question_sets (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                title       TEXT NOT NULL,
                units       TEXT NOT NULL,   -- JSON list of unit keys e.g. ["1","5"]
                difficulty  TEXT NOT NULL,   -- easy/medium/hard/mixed
                q_type      TEXT NOT NULL,   -- mc/frq/mixed
                num_q       INTEGER NOT NULL,
                share_code  TEXT UNIQUE NOT NULL,
                created_at  TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS questions (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                set_id       INTEGER NOT NULL REFERENCES question_sets(id) ON DELETE CASCADE,
                number       INTEGER NOT NULL,
                q_type       TEXT NOT NULL,        -- mc or frq
                stem         TEXT NOT NULL,
                unit         TEXT,
                difficulty   TEXT,
                -- MC fields
                option_a     TEXT,
                option_b     TEXT,
                option_c     TEXT,
                option_d     TEXT,
                correct      TEXT,                 -- A/B/C/D
                -- FRQ fields
                parts        TEXT,                 -- JSON: [{part, prompt, model_answer, points}]
                -- shared
                explanation  TEXT,
                image_path   TEXT
            );

            CREATE INDEX IF NOT EXISTS idx_q_set ON questions(set_id);
        """)
        # Safe migration for existing databases without image_path
        try:
            conn.execute("ALTER TABLE questions ADD COLUMN image_path TEXT")
        except sqlite3.OperationalError:
            pass  # column already exists


def create_set(title: str, units: list, difficulty: str, q_type: str, num_q: int) -> int:
    from datetime import datetime, timezone
    share_code = secrets.token_urlsafe(6)
    with get_conn() as conn:
        cur = conn.execute(
            """INSERT INTO question_sets (title, units, difficulty, q_type, num_q, share_code, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (title, json.dumps(units), difficulty, q_type, num_q, share_code,
             datetime.now(timezone.utc).isoformat()),
        )
        return cur.lastrowid


def insert_question(set_id: int, number: int, q: dict):
    with get_conn() as conn:
        conn.execute(
            """INSERT INTO questions
               (set_id, number, q_type, stem, unit, difficulty,
                option_a, option_b, option_c, option_d, correct, parts, explanation, image_path)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                set_id, number, q.get("type"),
                q.get("stem", ""), q.get("unit"), q.get("difficulty"),
                q.get("option_a"), q.get("option_b"), q.get("option_c"), q.get("option_d"),
                q.get("correct"),
                json.dumps(q.get("parts")) if q.get("parts") else None,
                q.get("explanation"),
                q.get("image_path"),
            ),
        )


def get_set(set_id: int) -> dict | None:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM question_sets WHERE id = ?", (set_id,)).fetchone()
        if not row:
            return None
        d = dict(row)
        d["units"] = json.loads(d["units"])
        d["questions"] = _get_questions(conn, set_id)
        return d


def get_set_by_code(code: str) -> dict | None:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM question_sets WHERE share_code = ?", (code,)).fetchone()
        if not row:
            return None
        d = dict(row)
        d["units"] = json.loads(d["units"])
        d["questions"] = _get_questions(conn, d["id"])
        return d


def _get_questions(conn: sqlite3.Connection, set_id: int) -> list[dict]:
    rows = conn.execute(
        "SELECT * FROM questions WHERE set_id = ? ORDER BY number", (set_id,)
    ).fetchall()
    result = []
    for row in rows:
        q = dict(row)
        if q.get("parts"):
            q["parts"] = json.loads(q["parts"])
        result.append(q)
    return result


def get_all_sets() -> list[dict]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM question_sets ORDER BY created_at DESC"
        ).fetchall()
        sets = []
        for row in rows:
            d = dict(row)
            d["units"] = json.loads(d["units"])
            sets.append(d)
        return sets


def delete_set(set_id: int):
    with get_conn() as conn:
        conn.execute("DELETE FROM question_sets WHERE id = ?", (set_id,))
