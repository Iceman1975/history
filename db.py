"""
db.py - SQLite-Speicher für Benutzer, Sitzungen und Lernfortschritt.

Absichtlich SQLite statt eines externen Datenbankservers: Die App läuft auf
einer einzelnen Maschine für eine Handvoll Lernende, ein zusätzlicher Dienst
wäre unnötige Komplexität. sqlite3 ist Teil der Python-Standardbibliothek.

Jeder Aufruf öffnet und schließt seine eigene Verbindung. Das kostet ein
paar Millisekunden, macht den Code aber frei von Thread-Sicherheitsfragen -
bei der zu erwartenden Last (einzelne Klasse, keine gleichzeitigen Anfragen
in nennenswerter Zahl) fällt das nicht ins Gewicht.
"""
import contextlib
import hashlib
import secrets
import sqlite3
from datetime import datetime, timedelta, timezone

SESSION_LIFETIME = timedelta(days=30)
PBKDF2_ITERATIONS = 260_000

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    salt TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sessions (
    token TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS task_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    task_id TEXT NOT NULL,
    points REAL NOT NULL,
    max_points REAL NOT NULL,
    quote REAL NOT NULL,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_task_results_user ON task_results(user_id, task_id);
CREATE TABLE IF NOT EXISTS lessons_heard (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    lesson_id TEXT NOT NULL,
    heard_at TEXT NOT NULL,
    PRIMARY KEY (user_id, lesson_id)
);
CREATE TABLE IF NOT EXISTS review_cards (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    misconception_id TEXT NOT NULL,
    text TEXT NOT NULL,
    correction TEXT NOT NULL,
    created_at TEXT NOT NULL,
    PRIMARY KEY (user_id, misconception_id)
);
"""


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _hash_password(password: str, salt: str) -> str:
    return hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("utf-8"), PBKDF2_ITERATIONS
    ).hex()


class DB:
    def __init__(self, path):
        self.path = str(path)
        with self._connect() as conn:
            conn.executescript(SCHEMA)

    @contextlib.contextmanager
    def _connect(self):
        conn = sqlite3.connect(self.path, timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    # --- Benutzer ---------------------------------------------------------

    def create_user(self, username: str, password: str) -> int:
        salt = secrets.token_hex(16)
        digest = _hash_password(password, salt)
        with self._connect() as conn:
            try:
                cur = conn.execute(
                    "INSERT INTO users (username, salt, password_hash, created_at) "
                    "VALUES (?, ?, ?, ?)",
                    (username, salt, digest, now_iso()),
                )
            except sqlite3.IntegrityError:
                raise ValueError("Benutzername ist bereits vergeben.")
            return cur.lastrowid

    def verify_user(self, username: str, password: str):
        with self._connect() as conn:
            row = conn.execute(
                "SELECT id, salt, password_hash FROM users WHERE username = ?", (username,)
            ).fetchone()
        if not row or _hash_password(password, row["salt"]) != row["password_hash"]:
            return None
        return row["id"]

    def username_for(self, user_id: int):
        with self._connect() as conn:
            row = conn.execute("SELECT username FROM users WHERE id = ?", (user_id,)).fetchone()
        return row["username"] if row else None

    # --- Sitzungen ----------------------------------------------------------

    def create_session(self, user_id: int) -> str:
        token = secrets.token_hex(32)
        expires = (datetime.now(timezone.utc) + SESSION_LIFETIME).isoformat()
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO sessions (token, user_id, created_at, expires_at) VALUES (?, ?, ?, ?)",
                (token, user_id, now_iso(), expires),
            )
        return token

    def user_for_session(self, token: str):
        if not token:
            return None
        with self._connect() as conn:
            row = conn.execute(
                "SELECT user_id, expires_at FROM sessions WHERE token = ?", (token,)
            ).fetchone()
            if not row:
                return None
            if row["expires_at"] < now_iso():
                conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
                return None
            return row["user_id"]

    def delete_session(self, token: str):
        with self._connect() as conn:
            conn.execute("DELETE FROM sessions WHERE token = ?", (token,))

    # --- Fortschritt --------------------------------------------------------

    def record_task_result(self, user_id, task_id, points, max_points, quote):
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO task_results (user_id, task_id, points, max_points, quote, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (user_id, task_id, points, max_points, quote, now_iso()),
            )

    def add_review_cards(self, user_id, cards):
        with self._connect() as conn:
            for c in cards:
                conn.execute(
                    "INSERT INTO review_cards (user_id, misconception_id, text, correction, created_at) "
                    "VALUES (?, ?, ?, ?, ?) "
                    "ON CONFLICT(user_id, misconception_id) DO UPDATE SET "
                    "text = excluded.text, correction = excluded.correction, created_at = excluded.created_at",
                    (user_id, c["id"], c["text"], c.get("correction", ""), now_iso()),
                )

    def mark_lesson_heard(self, user_id, lesson_id):
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO lessons_heard (user_id, lesson_id, heard_at) VALUES (?, ?, ?) "
                "ON CONFLICT(user_id, lesson_id) DO UPDATE SET heard_at = excluded.heard_at",
                (user_id, lesson_id, now_iso()),
            )

    def progress_for(self, user_id, history_limit=25):
        with self._connect() as conn:
            # Punkte/Höchstpunktzahl kommen aus demselben Versuch wie die beste
            # Trefferquote, nicht unabhängig per MAX() - sonst könnten Punkte
            # und Quote aus verschiedenen Versuchen stammen, wenn sich die
            # Höchstpunktzahl einer Aufgabe zwischen Versuchen ändert.
            tasks = {}
            for row in conn.execute(
                "SELECT task_id, points, max_points, quote, created_at FROM task_results "
                "WHERE user_id = ? ORDER BY created_at", (user_id,)
            ):
                cur = tasks.get(row["task_id"])
                attempts = (cur["attempts"] + 1) if cur else 1
                if not cur or row["quote"] >= cur["best"]:
                    best, best_points, max_points = row["quote"], row["points"], row["max_points"]
                else:
                    best, best_points, max_points = cur["best"], cur["bestPoints"], cur["maxPoints"]
                tasks[row["task_id"]] = {
                    "best": best, "bestPoints": best_points, "maxPoints": max_points,
                    "attempts": attempts, "last": row["created_at"],
                }
            lessons = {
                row["lesson_id"]: {"heard": True, "at": row["heard_at"]}
                for row in conn.execute(
                    "SELECT lesson_id, heard_at FROM lessons_heard WHERE user_id = ?", (user_id,)
                )
            }
            review = {
                row["misconception_id"]: {
                    "id": row["misconception_id"], "text": row["text"],
                    "correction": row["correction"], "at": row["created_at"],
                }
                for row in conn.execute(
                    "SELECT misconception_id, text, correction, created_at FROM review_cards "
                    "WHERE user_id = ?", (user_id,)
                )
            }
            history = [
                {"taskId": row["task_id"], "quote": row["quote"], "at": row["created_at"]}
                for row in conn.execute(
                    "SELECT task_id, quote, created_at FROM task_results WHERE user_id = ? "
                    "ORDER BY created_at DESC LIMIT ?", (user_id, history_limit)
                )
            ]
        return {"tasks": tasks, "lessons": lessons, "review": review, "history": history}
